from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class LibraryAnonThrottle(AnonRateThrottle):
    scope = 'library_anon'


class LibraryUserThrottle(UserRateThrottle):
    scope = 'library_user'

    def allow_request(self, request, view):
        return True if not request.user.is_authenticated else super().allow_request(request, view)


class BurstRateThrottle(UserRateThrottle):
    scope = 'burst'
