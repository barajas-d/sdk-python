"""MercadoPago API resource classes.

Each class maps to a MercadoPago REST API domain (payments, orders,
customers, etc.) and exposes CRUD and action methods.  All resources
extend :class:`~mercadopago.core.mp_base.MPBase`.
"""
from mercadopago.config.request_options import RequestOptions
from mercadopago.http.http_client import HttpClient
from mercadopago.resources.advanced_payment import AdvancedPayment
from mercadopago.resources.card import Card
from mercadopago.resources.card_token import CardToken
from mercadopago.resources.chargeback import Chargeback
from mercadopago.resources.claim import Claim
from mercadopago.core import MPBase
from mercadopago.resources.customer import Customer
from mercadopago.resources.disbursement_refund import DisbursementRefund
from mercadopago.resources.identification_type import IdentificationType
from mercadopago.resources.invoice import Invoice
from mercadopago.resources.merchant_order import MerchantOrder
from mercadopago.resources.oauth import OAuth
from mercadopago.resources.order import Order
from mercadopago.resources.order_checkout_pro import (
    OrderCheckoutProConfig,
    OrderCheckoutProInstallments,
    OrderCheckoutProInterestFree,
    OrderCheckoutProOnlineConfig,
    OrderCheckoutProPaymentMethod,
    OrderCheckoutProTrack,
    OrderCheckoutProDict,
)
from mercadopago.resources.payment import Payment
from mercadopago.resources.payment_methods import PaymentMethods
from mercadopago.resources.payout import Payout
from mercadopago.resources.plan import Plan
from mercadopago.resources.point import Point
from mercadopago.resources.pos import POS
from mercadopago.resources.preapproval import PreApproval
from mercadopago.resources.preference import Preference
from mercadopago.resources.qr_integrator import QRIntegrator
from mercadopago.resources.refund import Refund
from mercadopago.resources.release_report import ReleaseReport
from mercadopago.resources.settlement_report import SettlementReport
from mercadopago.resources.transaction_intent import TransactionIntent
from mercadopago.resources.wallet_connect import WalletConnect
from mercadopago.resources.subscription import Subscription
from mercadopago.resources.user import User
# Terminal also exposes update_operation_mode for PATCH /terminals/v1/setup;
# pass {"terminals": [{"id": "DEVICE-1", "operating_mode": "PDV"}]}.
from mercadopago.resources.terminal import Terminal


__all__ = (
    'AdvancedPayment',
    'Card',
    'CardToken',
    'Chargeback',
    'Claim',
    'Customer',
    'DisbursementRefund',
    'HttpClient',
    'IdentificationType',
    'Invoice',
    'MerchantOrder',
    'MPBase',
    'OAuth',
    'Order',
    'OrderCheckoutProConfig',
    'OrderCheckoutProInstallments',
    'OrderCheckoutProInterestFree',
    'OrderCheckoutProOnlineConfig',
    'OrderCheckoutProPaymentMethod',
    'OrderCheckoutProTrack',
    'OrderCheckoutProDict',
    'Payment',
    'PaymentMethods',
    'Payout',
    'Plan',
    'Point',
    'PreApproval',
    'Preference',
    'QRIntegrator',
    'Refund',
    'ReleaseReport',
    'SettlementReport',
    'RequestOptions',
    'Subscription',
    'Terminal',
    'TransactionIntent',
    'User',
    'POS',
    'Store',
    'WalletConnect',
)


from mercadopago.resources.store import Store


# Store is exported from its canonical resource module; no additional
# resource implementation is defined in this package.
def __getattr__(name):
    """Load the POS resource when requested without changing existing imports."""
    if name == 'POS':
        from mercadopago.resources.pos import POS
        return POS
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
