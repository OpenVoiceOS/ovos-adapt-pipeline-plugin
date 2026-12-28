"""``shutdown()`` takes the pipeline off the bus.

ovos-core replaces a pipeline plugin while the bus stays up. An old instance
that keeps its handlers answers next to the new one.
"""
from unittest import TestCase

from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_adapt.opm import AdaptPipeline, DomainAdaptPipeline, HierarchicalAdaptPipeline


class TestShutdown(TestCase):
    pipeline_class = AdaptPipeline

    def _listeners(self):
        return {t: len(self.bus.ee.listeners(t)) for t in self.bus.ee.event_names()
                if self.bus.ee.listeners(t)}

    def setUp(self):
        self.bus = FakeBus()
        self.before = self._listeners()
        self.pipeline = self.pipeline_class(self.bus, {})
        self.answers = []
        self.bus.on("intent.service.adapt.manifest", self.answers.append)
        self.before["intent.service.adapt.manifest"] = 1

    def _ask(self):
        self.answers.clear()
        self.bus.emit(Message("intent.service.adapt.manifest.get"))
        return len(self.answers)

    def test_no_listener_stays(self):
        self.assertEqual(sum(self._listeners().values()) - sum(self.before.values()), 14)
        self.pipeline.shutdown()
        self.assertEqual(self._listeners(), self.before)

    def test_only_the_new_instance_answers(self):
        self.assertEqual(self._ask(), 1)
        new = self.pipeline_class(self.bus, {})
        self.assertEqual(self._ask(), 2)
        self.pipeline.shutdown()
        self.assertEqual(self._ask(), 1)
        new.shutdown()
        self.assertEqual(self._ask(), 0)


class TestDomainShutdown(TestShutdown):
    pipeline_class = DomainAdaptPipeline


class TestHierarchicalShutdown(TestShutdown):
    pipeline_class = HierarchicalAdaptPipeline
