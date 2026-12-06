import io
import base64
import qrcode
import datetime
from datetime import timedelta
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import models
from django.db.models import Count, Avg, Q
from .models import User, Category, Complaint, WorkReport, Feedback, Notification, LeaveRequest
from django.shortcuts import render
from .models import LeaveRequest

# --- 1. WELCOME & REGISTRATION ---
def welcome(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    admin_exists = User.objects.filter(role='ADMIN').exists()
    if request.method == 'POST':
        role = request.POST.get('role')
        action = request.POST.get('action')
        if action == 'register':
            if role == 'ADMIN' and admin_exists:
                return redirect('login')
            return redirect(f'/register/?role={role}')
        else:
            return redirect('login')
    return render(request, 'welcome.html', {'admin_exists': admin_exists})

def register_student(request):
    role = request.GET.get('role', 'STUDENT')
    admin_exists = User.objects.filter(role='ADMIN').exists()
    if role == 'ADMIN' and admin_exists:
        return redirect('login')
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        role = request.POST.get('role', 'STUDENT')
        r = request.POST.get('room_number', '') if role == 'STUDENT' else ''
        spec = request.POST.get('specialization', '') if role == 'TECHNICIAN' else ''
        is_staff = True if role == 'ADMIN' else False
        is_superuser = True if role == 'ADMIN' else False
        user = User.objects.create_user(
            username=u,
            password=p,
            role=role,
            room_number=r,
            specialization=spec,
            is_staff=is_staff,
            is_superuser=is_superuser
        )
        login(request, user)
        return redirect('dashboard')
    return render(request, 'register.html', {'role': role})

# --- HELPER: ESCALATION & CURFEW SCAN ---
def check_and_escalate_complaints():
    threshold_time = timezone.now() - timedelta(hours=24)
    overdue_by_time = Complaint.objects.filter(
        status__in=['ASSIGNED', 'IN_PROGRESS'],
        updated_at__lt=threshold_time
    )
    today = datetime.date.today()
    overdue_by_date = Complaint.objects.filter(
        status__in=['ASSIGNED', 'IN_PROGRESS'],
        expected_completion__lt=today
    )
    overdue_complaints = (overdue_by_time | overdue_by_date).distinct()
    for comp in overdue_complaints:
        comp.status = 'ESCALATED'
        comp.save()
        admins = User.objects.filter(role='ADMIN')
        for admin in admins:
            Notification.objects.get_or_create(
                user=admin,
                message=f"ALERT: Task {comp.complaint_id} has exceeded its response time limit!"
            )

def check_late_returns():
    today = datetime.date.today()
    overdue_leaves = LeaveRequest.objects.filter(
        status='APPROVED',
        end_date__lt=today,
        is_returned=False
    )
    for leave in overdue_leaves:
        leave.status = 'LATE'
        leave.save()
        for admin in User.objects.filter(role='ADMIN'):
            Notification.objects.get_or_create(
                user=admin,
                message=f"🚨 CURFEW ALERT: Student {leave.student.username} (Room {leave.student.room_number}) is past return date!"
            )

# --- 2. DASHBOARD ROUTER ---
@login_required(login_url='/login/')
def dashboard(request):
    user = request.user
    if user.role == 'STUDENT':
        complaints = Complaint.objects.filter(student=user).prefetch_related('feedback').order_by('-created_at')
        leaves = LeaveRequest.objects.filter(student=user).order_by('-created_at')
        total = complaints.count()
        pending = complaints.filter(status__in=['SUBMITTED', 'UNDER_REVIEW', 'ASSIGNED', 'IN_PROGRESS']).count()
        resolved = complaints.filter(status__in=['COMPLETED', 'VERIFIED', 'CLOSED']).count()
        return render(request, 'student_dashboard.html', {
            'complaints': complaints,
            'leaves': leaves,
            'total': total,
            'pending': pending,
            'resolved': resolved
        })

    elif user.role == 'ADMIN':
        check_and_escalate_complaints()
        check_late_returns()

        all_complaints = Complaint.objects.all().select_related('student', 'technician', 'category').prefetch_related('feedback')
        complaints = all_complaints.order_by('-created_at')
        leaves = LeaveRequest.objects.all().select_related('student').order_by('-created_at')
        late_leaves = LeaveRequest.objects.filter(status='LATE', is_returned=False)

        counts = {
            'total': all_complaints.count(),
            'pending': all_complaints.filter(status='SUBMITTED').count(),
            'assigned': all_complaints.filter(status='ASSIGNED').count(),
            'in_progress': all_complaints.filter(status='IN_PROGRESS').count(),
            'escalated': all_complaints.filter(status='ESCALATED').count(),
            'completed': all_complaints.filter(status='COMPLETED').count(),
            'resolved': all_complaints.filter(status__in=['VERIFIED', 'CLOSED']).count(),
            'pending_leaves': leaves.filter(status='PENDING').count(),
            'approved_leaves': leaves.filter(status='APPROVED').count(),
            'rejected_leaves': leaves.filter(status='REJECTED').count(),
            'late_leaves': late_leaves.count(),
        }

        # Search & Filter Parameters
        status_filter = request.GET.get('status')
        category_filter = request.GET.get('category')
        priority_filter = request.GET.get('priority')
        location_filter = request.GET.get('location')
        tech_filter = request.GET.get('technician')
        search_query = request.GET.get('q')

        if status_filter:
            complaints = complaints.filter(status=status_filter)
        if category_filter:
            complaints = complaints.filter(category_id=category_filter)
        if priority_filter:
            complaints = complaints.filter(Q(admin_priority=priority_filter) | Q(suggested_priority=priority_filter))
        if location_filter:
            complaints = complaints.filter(location__icontains=location_filter)
        if tech_filter:
            complaints = complaints.filter(technician_id=tech_filter)
        if search_query:
            complaints = complaints.filter(
                Q(complaint_id__icontains=search_query) |
                Q(title__icontains=search_query) |
                Q(student__username__icontains=search_query) |
                Q(location__icontains=search_query)
            )

        technicians = User.objects.filter(role='TECHNICIAN').annotate(avg_rating=Avg('technician_tasks__feedback__rating'))
        categories = Category.objects.all()

        return render(request, 'admin_dashboard.html', {
            'complaints': complaints,
            'leaves': leaves,
            'late_leaves': late_leaves,
            'counts': counts,
            'technicians': technicians,
            'categories': categories,
            'selected_status': status_filter,
            'selected_category': category_filter,
            'selected_priority': priority_filter,
            'selected_location': location_filter,
            'selected_tech': tech_filter,
            'search_query': search_query,
        })

    elif user.role == 'TECHNICIAN':
        tasks = Complaint.objects.filter(technician=user).select_related('student', 'category').prefetch_related('feedback').order_by('-updated_at')
        return render(request, 'technician_dashboard.html', {'tasks': tasks})

    return redirect('login')

# --- 3. STUDENT & COMPLAINT ACTIONS ---
@login_required
def create_complaint(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        category_id = request.POST.get('category')
        desc = request.POST.get('description')
        loc = request.POST.get('location')
        prio = request.POST.get('priority')
        photo = request.FILES.get('photo')
        comp = Complaint.objects.create(
            student=request.user,
            title=title,
            category_id=category_id,
            description=desc,
            location=loc,
            suggested_priority=prio,
            photo=photo
        )
        messages.success(request, f"Complaint Created! Tracking ID: {comp.complaint_id}")
        return redirect('complaint_detail', complaint_id=comp.complaint_id)
    categories = Category.objects.all()
    return render(request, 'create_complaint.html', {'categories': categories})

@login_required
def complaint_detail(request, complaint_id):
    complaint = get_object_or_404(
        Complaint.objects.select_related('student', 'technician', 'category').prefetch_related('feedback', 'work_report'),
        complaint_id=complaint_id
    )
    technicians = User.objects.filter(role='TECHNICIAN') if request.user.role == 'ADMIN' else None
    return render(request, 'complaint_detail.html', {'complaint': complaint, 'technicians': technicians})

@login_required
def reopen_complaint(request, complaint_id):
    if request.user.role != 'STUDENT':
        messages.error(request, "Only students can reopen complaints.")
        return redirect('dashboard')
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id, student=request.user)
    if complaint.status in ['COMPLETED', 'VERIFIED', 'CLOSED']:
        complaint.status = 'REOPENED'
        complaint.admin_priority = 'HIGH'
        complaint.save()
        for admin in User.objects.filter(role='ADMIN'):
            Notification.objects.create(
                user=admin,
                message=f"REOPENED: Complaint {complaint.complaint_id} was reopened by {request.user.username}!"
            )
        messages.success(request, f"Complaint {complaint.complaint_id} has been reopened with HIGH priority.")
    else:
        messages.error(request, "This complaint cannot be reopened at its current status.")
    return redirect('complaint_detail', complaint_id=complaint.complaint_id)

@login_required
def submit_feedback(request, complaint_id):
    if request.user.role != 'STUDENT':
        messages.error(request, "Only students can submit feedback.")
        return redirect('dashboard')
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id, student=request.user)
    if complaint.status not in ['COMPLETED', 'VERIFIED', 'CLOSED', 'REOPENED']:
        messages.error(request, "You can only provide feedback for completed or closed complaints.")
        return redirect('complaint_detail', complaint_id=complaint.complaint_id)
    if request.method == 'POST':
        rating = request.POST.get('rating')
        comment = request.POST.get('comment', '')
        if not rating:
            messages.error(request, "Please select a star rating.")
            return redirect('complaint_detail', complaint_id=complaint.complaint_id)
        Feedback.objects.update_or_create(
            complaint=complaint,
            defaults={'rating': int(rating), 'comment': comment}
        )
        if complaint.technician:
            Notification.objects.create(
                user=complaint.technician,
                message=f"New {rating}-star feedback received for complaint {complaint.complaint_id}!"
            )
        messages.success(request, "Thank you! Your feedback has been submitted.")
    return redirect('complaint_detail', complaint_id=complaint.complaint_id)

# --- 4. LEAVE REQUEST SYSTEM & GATE PASS ---
@login_required
def apply_leave(request):
    if request.user.role != 'STUDENT':
        messages.error(request, "Only students can apply for leave.")
        return redirect('dashboard')
    if request.method == 'POST':
        start = request.POST.get('start_date')
        end = request.POST.get('end_date')
        reason = request.POST.get('reason')
        destination = request.POST.get('destination')
        leave = LeaveRequest.objects.create(
            student=request.user,
            start_date=start,
            end_date=end,
            reason=reason,
            destination=destination
        )
        for admin in User.objects.filter(role='ADMIN'):
            Notification.objects.create(
                user=admin,
                message=f"New Leave Request ({leave.leave_id}) submitted by {request.user.username}."
            )
        messages.success(request, f"Leave Request Submitted Successfully! ID: {leave.leave_id}")
        return redirect('leave_list')
    return render(request, 'apply_leave.html')

@login_required
def leave_list(request):
    # Filter leaves based on user role
    if request.user.role == 'ADMIN':
        leaves = LeaveRequest.objects.all().order_by('-created_at')
    else:
        leaves = LeaveRequest.objects.filter(student=request.user).order_by('-created_at')

    # Status counts for top cards
    pending_count = leaves.filter(status='PENDING').count()
    approved_count = leaves.filter(status__in=['APPROVED', 'LATE']).count()
    rejected_count = leaves.filter(status='REJECTED').count()

    return render(request, 'leave_list.html', {
        'leaves': leaves,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
    })

@login_required
def leave_detail(request, leave_id):
    leave = get_object_or_404(LeaveRequest, leave_id=leave_id)
    qr_b64 = None
    if leave.status in ['APPROVED', 'LATE']:
        qr_img = qrcode.make(f"GATE_PASS:{leave.leave_id}:{leave.student.username}")
        buf = io.BytesIO()
        qr_img.save(buf, format='PNG')
        qr_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')

    is_late = leave.status == 'APPROVED' and datetime.date.today() > leave.end_date
    return render(request, 'leave_detail.html', {'leave': leave, 'qr_code': qr_b64, 'is_late': is_late})

@login_required
def update_leave_status(request, leave_id, status):
    if request.user.role != 'ADMIN':
        messages.error(request, "Only admins can update leave requests.")
        return redirect('dashboard')
    leave = get_object_or_404(LeaveRequest, leave_id=leave_id)
    if status in ['APPROVED', 'REJECTED']:
        leave.status = status
        if status == 'REJECTED':
            leave.rejection_reason = request.POST.get('rejection_reason', 'Not specified')
        leave.save()
        Notification.objects.create(
            user=leave.student,
            message=f"Your Leave Request ({leave.leave_id}) has been {status.lower()}."
        )
        messages.success(request, f"Leave request {leave.leave_id} updated to {status}.")
    return redirect('leave_list')

def parent_approve_leave(request, token, action):
    leave = get_object_or_404(LeaveRequest, parent_token=token)
    if action == 'approve':
        leave.parent_approval_status = 'APPROVED'
        messages.success(request, "Guardian Approval Recorded!")
    elif action == 'reject':
        leave.parent_approval_status = 'REJECTED'
        leave.status = 'REJECTED'
        messages.error(request, "Leave rejected by guardian.")
    leave.save()
    return render(request, 'parent_approval_success.html', {'leave': leave, 'action': action})

# --- 5. ADMIN ACTIONS ---
@login_required
def assign_technician(request, complaint_id):
    if request.user.role != 'ADMIN':
        return redirect('dashboard')
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    if request.method == 'POST':
        tech_id = request.POST.get('technician_id')
        admin_prio = request.POST.get('admin_priority', 'MEDIUM')
        complaint.technician_id = tech_id
        complaint.admin_priority = admin_prio
        complaint.status = 'ASSIGNED'
        complaint.assigned_at = timezone.now()
        days = 1 if admin_prio in ['HIGH', 'CRITICAL'] else 3
        complaint.expected_completion = datetime.date.today() + datetime.timedelta(days=days)
        complaint.save()
        if complaint.technician:
            Notification.objects.create(
                user=complaint.technician,
                message=f"New Task Assigned: {complaint.complaint_id}"
            )
            Notification.objects.create(
                user=complaint.student,
                message=f"Your complaint {complaint.complaint_id} has been assigned to {complaint.technician.username}."
            )
    return redirect('dashboard')

@login_required
def verify_complaint(request, complaint_id):
    if request.user.role != 'ADMIN':
        return redirect('dashboard')
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    complaint.status = 'CLOSED'
    complaint.save()
    Notification.objects.create(
        user=complaint.student,
        message=f"Complaint {complaint.complaint_id} verified and closed."
    )
    return redirect('dashboard')

@login_required
def analytics_dashboard(request):
    if request.user.role != 'ADMIN':
        return redirect('dashboard')
    category_data = Category.objects.annotate(total_complaints=Count('complaint')).values('name', 'total_complaints')
    cat_labels = [c['name'] for c in category_data]
    cat_counts = [c['total_complaints'] for c in category_data]
    technicians = User.objects.filter(role='TECHNICIAN').annotate(
        completed_tasks=Count('technician_tasks', filter=Q(technician_tasks__status__in=['COMPLETED', 'VERIFIED', 'CLOSED']))
    )
    return render(request, 'analytics.html', {
        'cat_labels': cat_labels,
        'cat_counts': cat_counts,
        'technicians': technicians,
    })

# --- 6. TECHNICIAN ACTIONS ---
@login_required
def update_status(request, complaint_id, status):
    if request.user.role != 'TECHNICIAN':
        return redirect('dashboard')
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    complaint.status = status
    complaint.save()
    return redirect('complaint_detail', complaint_id=complaint_id)

@login_required
def submit_work_report(request, complaint_id):
    if request.user.role != 'TECHNICIAN':
        return redirect('dashboard')
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    if request.method == 'POST':
        work = request.POST.get('work_done')
        mats = request.POST.get('materials_used')
        cost = request.POST.get('cost', 0.0)
        proof = request.FILES.get('proof_photo')
        WorkReport.objects.create(
            complaint=complaint,
            technician=request.user,
            work_done=work,
            materials_used=mats,
            cost=cost,
            proof_photo=proof
        )
        complaint.status = 'COMPLETED'
        complaint.save()
        Notification.objects.create(
            user=complaint.student,
            message=f"Technician completed work on {complaint.complaint_id}. Waiting for verification."
        )
    return redirect('dashboard')

@login_required
def accept_task(request, complaint_id):
    if request.user.role != 'TECHNICIAN':
        return redirect('dashboard')
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    complaint.status = 'IN_PROGRESS'
    complaint.save()
    Notification.objects.create(
        user=complaint.student,
        message=f"Technician accepted work on complaint {complaint.complaint_id}."
    )
    return redirect('complaint_detail', complaint_id=complaint_id)

@login_required
def reject_task(request, complaint_id):
    if request.user.role != 'TECHNICIAN':
        return redirect('dashboard')
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    complaint.technician = None
    complaint.status = 'SUBMITTED'
    complaint.assigned_at = None
    complaint.expected_completion = None
    complaint.save()
    for admin in User.objects.filter(role='ADMIN'):
        Notification.objects.create(
            user=admin,
            message=f"Technician {request.user.username} declined task {complaint.complaint_id}."
        )
    return redirect('dashboard')

# --- 7. UTILITY ACTIONS ---
@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password was successfully updated!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'change_password.html', {'form': form})

def verify_complaint(request, complaint_id):
    if request.method == 'POST':
        complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
        complaint.status = 'CLOSED'
        complaint.save()
        messages.success(request, f"Complaint {complaint_id} verified and closed successfully!")
        return redirect('dashboard')
    return redirect('dashboard')

def submit_work_report(request, complaint_id):
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    
    if request.method == 'POST':
        work_done = request.POST.get('work_done')
        parts_used = request.POST.get('parts_used', '')
        cost = request.POST.get('cost', 0)
        
        # update_or_create updates the existing report if present, or creates a new one
        report, created = WorkReport.objects.update_or_create(
            complaint=complaint,
            defaults={
                'technician': request.user,    # Required by database!
                'work_done': work_done,
                'materials_used': parts_used,  # Matches models.py
                'cost': cost,                  # Matches models.py
            }
        )
        
        # Mark complaint status as COMPLETED
        complaint.status = 'COMPLETED'
        complaint.save()
        
        messages.success(request, "Work report submitted successfully!")
        return redirect('dashboard')
        
    return redirect('complaint_detail', complaint_id=complaint_id)