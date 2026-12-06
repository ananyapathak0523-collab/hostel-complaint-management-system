import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings

class User(AbstractUser):
    ROLE_CHOICES = (
        ('STUDENT', 'Student'),
        ('ADMIN', 'Admin'),
        ('TECHNICIAN', 'Technician'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='STUDENT')
    phone = models.CharField(max_length=15, blank=True, null=True)
    room_number = models.CharField(max_length=20, blank=True, null=True)
    specialization = models.CharField(max_length=50, blank=True, null=True)

    @property
    def unread_notifications_count(self):
        """Returns the count of unread notifications for template rendering."""
        return self.notifications.filter(is_read=False).count()

class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Complaint(models.Model):
    PRIORITY_CHOICES = (
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('CRITICAL', 'Critical'),
    )
    STATUS_CHOICES = (
        ('SUBMITTED', 'Submitted'),
        ('UNDER_REVIEW', 'Under Review'),
        ('ASSIGNED', 'Assigned'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('VERIFIED', 'Verified'),
        ('CLOSED', 'Closed'),
        ('REOPENED', 'Reopened'),
        ('ESCALATED', 'Escalated'),
    )

    complaint_id = models.CharField(max_length=20, unique=True, editable=False)
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='student_complaints')
    technician = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='technician_tasks')
    title = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    description = models.TextField()
    location = models.CharField(max_length=200, help_text="e.g. Block A, Floor 2, Room 204")
    suggested_priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='MEDIUM')
    admin_priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SUBMITTED')
    photo = models.ImageField(upload_to='complaints/', blank=True, null=True)
    assigned_at = models.DateTimeField(null=True, blank=True)
    expected_completion = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.complaint_id:
            self.complaint_id = f"HC-{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.complaint_id} - {self.title}"

class WorkReport(models.Model):
    complaint = models.OneToOneField(Complaint, on_delete=models.CASCADE, related_name='work_report')
    technician = models.ForeignKey(User, on_delete=models.CASCADE)
    work_done = models.TextField()
    materials_used = models.TextField(blank=True, null=True)
    cost = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    proof_photo = models.ImageField(upload_to='work_proofs/', blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

class Feedback(models.Model):
    complaint = models.OneToOneField(Complaint, on_delete=models.CASCADE, related_name='feedback')
    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Rating from 1 (Poor) to 5 (Excellent)"
    )
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.complaint.complaint_id} - {self.rating} Stars"

class LeaveRequest(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('LATE', 'Late / Overdue'),
    )
    PARENT_STATUS_CHOICES = (
        ('PENDING', 'Pending Parent'),
        ('APPROVED', 'Approved by Parent'),
        ('REJECTED', 'Rejected by Parent'),
    )

    leave_id = models.CharField(max_length=20, unique=True, editable=False)
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='leave_requests')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    destination = models.CharField(max_length=200, help_text="e.g. Home, Hospital, City")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    parent_approval_status = models.CharField(max_length=20, choices=PARENT_STATUS_CHOICES, default='PENDING')
    parent_token = models.UUIDField(default=uuid.uuid4, editable=False)
    is_returned = models.BooleanField(default=False)
    rejection_reason = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.leave_id:
            self.leave_id = f"LV-{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.leave_id} - {self.student.username} ({self.status})"

class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200, default="Notification")
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification for {self.user.username}: {self.title}"

class ComplaintComment(models.Model):
    complaint = models.ForeignKey('Complaint', on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)