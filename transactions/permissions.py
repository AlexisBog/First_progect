from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOwner(BasePermission):
    """Дозвіл доступу до об'єкта лише його власнику."""

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id


class IsStaffOrReadOnly(BasePermission):
    """Читання дозволено автентифікованим користувачам, зміна — лише персоналу."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return bool(request.user and request.user.is_staff)
