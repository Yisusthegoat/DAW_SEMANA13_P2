from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class ShopAnonThrottle(AnonRateThrottle):
    scope = 'shop_anon'


class ShopUserThrottle(UserRateThrottle):
    scope = 'shop_user'

    def allow_request(self, request, view):
        return True if not request.user.is_authenticated else super().allow_request(request, view)


class CheckoutRateThrottle(UserRateThrottle):
    scope = 'checkout'


class SearchRateThrottle(UserRateThrottle):
    scope = 'search'

    def allow_request(self, request, view):
        return super().allow_request(request, view) if request.query_params.get('search') else True


SHOP_THROTTLES = [ShopAnonThrottle, ShopUserThrottle, SearchRateThrottle]
