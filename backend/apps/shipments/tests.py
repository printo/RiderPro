from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.authentication.models import RiderAccount

from .models import Shipment
from .pops_order_receiver import RiderChangeRefused, receive_order_from_pops


class RiderChangeFromPiaTests(TestCase):
    def setUp(self):
        for rider_id in ('R1', 'R2'):
            RiderAccount.objects.create(
                rider_id=rider_id, full_name=rider_id, is_active=True, is_approved=True
            )
        self.shipment = receive_order_from_pops({'orderId': 501}, 'R1')

    def resend(self, employee_id, **extra):
        return receive_order_from_pops({'orderId': 501, **extra}, employee_id)

    def test_a_plain_repeat_keeps_the_first_rider(self):
        self.assertEqual(self.resend('R2').employee_id, 'R1')

    def test_a_marked_repeat_moves_the_job(self):
        shipment = self.resend('R2', riderChange=True)
        self.assertEqual(shipment.id, self.shipment.id)
        self.assertEqual(shipment.employee_id, 'R2')
        self.assertEqual(Shipment.objects.filter(pops_order_id=501).count(), 1)

    def test_no_rider_named_leaves_the_job_alone(self):
        self.assertEqual(self.resend('unassigned', riderChange=True).employee_id, 'R1')

    def test_refused_once_the_rider_has_the_goods(self):
        Shipment.objects.filter(id=self.shipment.id).update(status='Collected')
        with self.assertRaises(RiderChangeRefused):
            self.resend('R2', riderChange=True)
        self.assertEqual(Shipment.objects.get(id=self.shipment.id).employee_id, 'R1')

    def test_refused_for_a_rider_who_is_not_approved(self):
        RiderAccount.objects.filter(rider_id='R2').update(is_approved=False)
        with self.assertRaises(RiderChangeRefused):
            self.resend('R2', riderChange=True)
        self.assertEqual(Shipment.objects.get(id=self.shipment.id).employee_id, 'R1')


@override_settings(RIDER_PRO_API_KEYS={'pops': {'key': 'pia-key', 'active': True}})
class RiderChangeWebhookTests(TestCase):
    URL = '/api/v1/webhooks/receive-order'

    def setUp(self):
        for rider_id in ('R1', 'R2'):
            RiderAccount.objects.create(
                rider_id=rider_id, full_name=rider_id, is_active=True, is_approved=True
            )
        self.shipment = receive_order_from_pops({'orderId': 501}, 'R1')
        self.body = {'shipments': [{'orderId': 501, 'employeeId': 'R2', 'riderChange': True}]}

    def rider(self):
        return Shipment.objects.get(id=self.shipment.id).employee_id

    def test_pia_with_its_key_moves_the_job(self):
        reply = APIClient().post(self.URL, self.body, format='json', HTTP_X_API_KEY='pia-key')
        self.assertEqual(reply.status_code, 201, reply.data)
        self.assertEqual(self.rider(), 'R2')

    def test_a_login_that_is_not_a_manager_cannot_move_the_job(self):
        client = APIClient()
        client.force_authenticate(user=get_user_model().objects.create(username='driver', role='driver'))
        reply = client.post(self.URL, self.body, format='json')
        self.assertEqual(reply.status_code, 201, reply.data)  # treated as an ordinary repeat
        self.assertEqual(self.rider(), 'R1')

    def test_a_refusal_names_the_shipment_and_the_reason(self):
        Shipment.objects.filter(id=self.shipment.id).update(status='Collected')
        reply = APIClient().post(self.URL, self.body, format='json', HTTP_X_API_KEY='pia-key')
        self.assertEqual(reply.status_code, 400)
        self.assertEqual(
            reply.data['errors'],
            ['Shipment 1 (orderId: 501): Cannot change rider. Shipment is already Collected in RiderPro.'],
        )
        self.assertEqual(self.rider(), 'R1')
