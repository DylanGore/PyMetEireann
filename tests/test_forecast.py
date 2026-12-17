'''Tests for the daily forecast.'''
import datetime

import pytest

import meteireann

UTC = datetime.timezone.utc
START = datetime.datetime(2026, 12, 17, 0, 0, tzinfo=UTC)


def _hourly_data(hours=8 * 24):
    '''Build forecast data with one hourly entry per hour from START.'''
    entries = []
    for hour in range(hours):
        stamp = (START + datetime.timedelta(hours=hour)).strftime('%Y-%m-%dT%H:%M:%SZ')
        entries.append({
            '@from': stamp,
            '@to': stamp,
            'location': {'temperature': {'@value': str(hour % 24)}},
        })
    return {'product': {'time': entries}}


def _freeze_now(monkeypatch, now):
    '''Make datetime.now() in the library return the given time.'''
    class FrozenDatetime(datetime.datetime):
        '''Datetime with a fixed now().'''
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    monkeypatch.setattr(meteireann.datetime, 'datetime', FrozenDatetime)


@pytest.mark.parametrize(
    ('now', 'today'),
    [
        (datetime.datetime(2026, 12, 17, 9, 30, tzinfo=UTC), datetime.datetime(2026, 12, 17, 12, tzinfo=UTC)),
        (datetime.datetime(2026, 12, 17, 16, 30, tzinfo=UTC), datetime.datetime(2026, 12, 17, 16, tzinfo=UTC)),
    ],
    ids=['before_noon', 'after_noon'],
)
def test_daily_forecast_starts_today(monkeypatch, now, today):
    '''The daily forecast starts with today, followed by the next five days at noon.'''
    _freeze_now(monkeypatch, now)
    weather = meteireann.WeatherData(websession=object())
    weather.data = _hourly_data()

    forecast = weather.get_forecast(UTC)

    assert [day['datetime'] for day in forecast] == [today] + [
        datetime.datetime(2026, 12, 17 + k, 12, tzinfo=UTC) for k in range(1, 6)
    ]
    # Today's temperatures only cover the hours still to come.
    assert forecast[0]['templow'] == today.hour
    assert forecast[0]['temperature'] == 23
