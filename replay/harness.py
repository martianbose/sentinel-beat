from dataclasses import dataclass, field
from typing import Callable, Iterable
import copy, hashlib, json, random

@dataclass(frozen=True)
class SignalEvent:
    ts: int
    h3_cell: str
    source: str
    value: float
    meta: dict = field(default_factory=dict)

@dataclass
class ReplayConfig:
    seed: int = 42
    transit_delay_sec: int = 300
    dropout_cells: set[str] = field(default_factory=set)
    dropout_sources: set[str] = field(default_factory=set)
    storm_cell: str | None = None
    storm_multiplier: float = 8.0
    storm_window: tuple[int, int] = (0, 0)

def inject_transit_delay(events: list[SignalEvent], delay_sec: int) -> list[SignalEvent]:
    return [SignalEvent(ev.ts + delay_sec, ev.h3_cell, ev.source, ev.value, {**ev.meta, "original_ts": ev.ts, "delayed_by_sec": delay_sec}) if ev.source == "transit" else ev for ev in events]

def inject_sensor_dropout(events: list[SignalEvent], cells: set[str], sources: set[str]) -> list[SignalEvent]:
    return [ev for ev in events if not (ev.h3_cell in cells and ev.source in sources)]

def inject_false_alarm_storm(events: list[SignalEvent], cell: str | None, window: tuple[int, int], multiplier: float) -> list[SignalEvent]:
    if not cell:
        return events
    start, end = window
    return [SignalEvent(ev.ts, ev.h3_cell, ev.source, ev.value * multiplier, {**ev.meta, "injected_storm": True}) if ev.h3_cell == cell and ev.source == "call_311" and start <= ev.ts <= end else ev for ev in events]

class DeterministicReplayHarness:
    def __init__(self, base_events: Iterable[SignalEvent], config: ReplayConfig):
        self.base_events = list(base_events)
        self.config = config
        self._rng = random.Random(config.seed)
    def build_stream(self) -> list[SignalEvent]:
        stream = copy.deepcopy(self.base_events)
        transforms: list[Callable[[list[SignalEvent]], list[SignalEvent]]] = [lambda es: inject_transit_delay(es, self.config.transit_delay_sec), lambda es: inject_sensor_dropout(es, self.config.dropout_cells, self.config.dropout_sources), lambda es: inject_false_alarm_storm(es, self.config.storm_cell, self.config.storm_window, self.config.storm_multiplier)]
        for fn in transforms:
            stream = fn(stream)
        stream.sort(key=lambda e: (e.ts, e.h3_cell, e.source, e.value))
        return stream
    def fingerprint(self, stream: list[SignalEvent]) -> str:
        payload = json.dumps([(e.ts, e.h3_cell, e.source, round(e.value, 6)) for e in stream], separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()[:16]
