"""Read scheduled local media for an external receiver without starting the stock player."""
from pathlib import Path

from fs42.liquid_manager import ScheduleNotFound, ScheduleQueryNotInBounds
from fs42.metadata_io import MetadataIO
from fs42.play_point_query import PlayPointQuery
from fs42.station_manager import StationManager


class RoddyPlayout:
    def __init__(self):
        self.stations = StationManager()
        self.query = PlayPointQuery()

    def neighbors(self, channel):
        cable = sorted(s['channel_number'] for s in self.stations.stations
                       if s['network_type'] == 'standard' and s['channel_number'] not in (3, 4))
        if channel not in cable:
            return []
        index = cable.index(channel)
        return list(dict.fromkeys(n for step in (-1, 1)
                    if (n := cable[(index+step) % len(cable)]) != channel))

    def segment(self, channel, when):
        station = self.stations.station_by_channel(channel)
        if not station or station['network_type'] != 'standard':
            return None
        try:
            point = self.query.get_play_point(station['network_name'], when)
        except (ScheduleNotFound, ScheduleQueryNotInBounds):
            return None
        if not point:
            return None
        entry = point.plan[point.index]
        if entry.is_stream or not Path(entry.path).is_file():
            return None
        meta = MetadataIO.read(entry.path) or {}
        return dict(path=entry.path, title=MetadataIO.pick_title(meta) or Path(entry.path).stem,
                    program=point.block_title, role=entry.content_type,
                    offset=entry.skip+point.offset, remaining=entry.duration-point.offset)
