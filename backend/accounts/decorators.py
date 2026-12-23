from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def role_required(*roles):
    """Allow only the given roles (role-based access control, REQ-4 / SEC-3)."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


ORGANIZER_ROLES = ("LEADER", "ADMIN")
organizer_required = role_required(*ORGANIZER_ROLES)
student_required = role_required("STUDENT")
admin_required = role_required("ADMIN")
