"""MercadoPago API resource classes.

Each class maps to a MercadoPago REST API domain (payments, orders,
customers, etc.) and exposes CRUD and action methods.  All resources
extend :class:`~mercadopago.core.mp_base.MPBase`.

``POS`` manages QR point-of-sale locations (including lookup, update, and
removal by identifier); ``Point`` manages physical payment devices instead.
The ``POS`` resource also lists a user's POS via ``list_by_user(user_id)``;
the SDK returns the HTTP response envelope without assuming a response schema.
``Store`` supports lookup by store ID and user-scoped creation, search (with
optional ``external_id`` query), update, and deletion via the SDK facade.
"""
from mercadopago.config.request_options import RequestOptions
from mercadopago.http.http_client import HttpClient
from mercadopago.resources.advanced_payment import AdvancedPayment
from mercadopago.resources.card import Card
from mercadopago.resources.card_token import CardToken
from mercadopago.resources.chargeback import Chargeback
from mercadopago.resources.claim import Claim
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
from mercadopago.resources.refund import Refund
from mercadopago.resources.release_report import ReleaseReport
from mercadopago.resources.settlement_report import SettlementReport
from mercadopago.resources.subscription import Subscription
from mercadopago.resources.user import User
from mercadopago.resources.qr_integrator import QRIntegrator
from mercadopago.resources.store import Store
from mercadopago.resources.terminal import Terminal
from mercadopago.resources.wallet_connect import WalletConnect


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
    'POS',
    'PreApproval',
    'Preference',
    'Refund',
    'RequestOptions',
    'QRIntegrator',
    'ReleaseReport',
    'SettlementReport',
    'Subscription',
    'Store',
    'Terminal',
    'User',
    'WalletConnect',
)
