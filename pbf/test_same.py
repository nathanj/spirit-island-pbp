# git show master:./models.py > old_models.py
# git show master:./views.py > old_views.py

import os

from django.test import TestCase

os.environ['IPC_METHOD'] = 'delay_setup_for_testing'

from .models import spirit_thresholds, card_thresholds
from .old_models import spirit_thresholds as old_spirit_thresholds, card_thresholds as old_card_thresholds
from .views import spirit_additional_cards, spirit_remove_cards
from .old_views import spirit_additional_cards as old_spirit_additional_cards, spirit_remove_cards as old_spirit_remove_cards

class Test(TestCase):
    def test_spirit_thresholds(self):
        def inner_tuple(thresh):
            x, y, elts = thresh
            return (x, y, tuple(elts) if isinstance(elts, list) else elts)
        self.assertEqual(spirit_thresholds, {k: tuple(inner_tuple(v) for v in vs) for k, vs in old_spirit_thresholds.items()})

    def test_card_thresholds(self):
        self.assertEqual(card_thresholds, {k: tuple(vs) for k, vs in old_card_thresholds.items()})

    def test_add_cards(self):
        self.assertEqual(spirit_additional_cards, {k: tuple(vs) for k, vs in old_spirit_additional_cards.items()})

    def test_remove_cards(self):
        self.assertEqual(spirit_remove_cards, {k: tuple(vs) for k, vs in old_spirit_remove_cards.items()})
