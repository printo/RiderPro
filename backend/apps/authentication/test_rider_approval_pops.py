"""
Approving or creating a rider reports what PIA (POPS) really answered.

    python manage.py test apps.authentication.test_rider_approval_pops
"""
from unittest.mock import Mock, patch

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.authentication.models import RiderAccount, User


def pops_answers(status_code, body=None):
    return patch(
        'utils.pops_client.pops_client.session.post',
        return_value=Mock(status_code=status_code, json=lambda: body or {}, text=''),
    )


class RiderApprovalReportsPopsResultTests(TestCase):
    def setUp(self):
        manager = User.objects.create(username='ops', is_ops_team=True, access_token='token')
        self.client = APIClient()
        self.client.force_authenticate(user=manager)
        self.rider = RiderAccount.objects.create(rider_id='R1', full_name='Rider', phone='9000000001')

    def approve(self):
        response = self.client.post(reverse('authentication:approve_user', args=[f'rider:{self.rider.pk}']))
        self.rider.refresh_from_db()
        return response

    def test_refused_by_pops_means_not_approved(self):
        with pops_answers(403):
            response = self.approve()
        self.assertEqual(response.status_code, 400)
        self.assertIn('not approved', response.json()['message'])
        self.assertFalse(self.rider.is_approved)

    def test_added_to_pops_means_approved(self):
        with pops_answers(201, {'id': 7}):
            response = self.approve()
        self.assertEqual(response.json()['message'], 'Rider approved successfully')
        self.assertTrue(self.rider.is_approved)
        self.assertEqual(self.rider.pops_rider_id, 7)

    def test_another_pops_failure_still_approves(self):
        with pops_answers(500):
            self.approve()
        self.assertTrue(self.rider.is_approved)

    def test_create_rider_refused_by_pops_says_no_access(self):
        with patch('apps.authentication.views.get_user_pops_token', return_value='token'), pops_answers(403):
            response = self.client.post(
                reverse('authentication:pops_create_rider'), {'name': 'R', 'homebaseId': '291'}, format='json'
            )
        self.assertEqual(response.status_code, 400)
        self.assertIn('you do not have access', response.json()['message'])
