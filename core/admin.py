from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Category, Complaint, WorkReport, Feedback, LeaveRequest, Notification, ComplaintComment

class CustomUserAdmin(UserAdmin):
    model = User
    list_display = ['username', 'email', 'role', 'room_number', 'is_staff']
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Role Info', {'fields': ('role', 'phone', 'room_number', 'specialization')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Custom Role Info', {'fields': ('role', 'phone', 'room_number', 'specialization')}),
    )

admin.site.register(User, CustomUserAdmin)
admin.site.register(Category)
admin.site.register(Complaint)
admin.site.register(WorkReport)
admin.site.register(Feedback)
admin.site.register(LeaveRequest)
admin.site.register(Notification)
admin.site.register(ComplaintComment)