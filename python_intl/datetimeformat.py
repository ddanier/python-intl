from __future__ import annotations

import dataclasses
import datetime as dt
import zoneinfo
from functools import cached_property
from typing import TYPE_CHECKING, Literal, override

import icu

from ._utils import _FormattedPartSpan
from .locale import Locale

if TYPE_CHECKING:
    from collections.abc import Iterable
    from typing import NotRequired, TypedDict

    from ._types import (
        DayFormatT,
        DayPeriodFormatT,
        EraFormatT,
        FractionSecondDigitsFormatT,
        Hour12T,
        HourCycleT,
        HourFormatT,
        LocaleMatcherT,
        MinuteFormatT,
        MonthFormatT,
        SecondFormatT,
        TimezoneNameFormatT,
        WeekdayFormatT,
        YearFormatT,
    )

    type DatetimeFormattedPartTypeT = Literal[
        "literal", "unknown",
        "era", "year", "month", "weekday", "day", "day_period",
        "hour", "minute", "second", "fraction_second_digits",
        "time_zone_name",
    ]

    # Important: Must be the same as DateTimeFormatOptions
    # (nothing is required, as this will be used to construct a
    # DateTimeFormatOptions instance, so default values apply then)
    class DateTimeFormatOptionsDictT(TypedDict):
        locale_matcher: NotRequired[LocaleMatcherT]
        time_zone: NotRequired[str]
        hour12: NotRequired[Hour12T]
        hour_cycle: NotRequired[HourCycleT]

        era: NotRequired[EraFormatT]
        year: NotRequired[YearFormatT]
        month: NotRequired[MonthFormatT]
        weekday: NotRequired[WeekdayFormatT]
        day: NotRequired[DayFormatT]
        day_period: NotRequired[DayPeriodFormatT]
        hour: NotRequired[HourFormatT]
        minute: NotRequired[MinuteFormatT]
        second: NotRequired[SecondFormatT]
        fraction_second_digits: NotRequired[FractionSecondDigitsFormatT]
        time_zone_name: NotRequired[TimezoneNameFormatT]

_PATTERN_SYMBOLS = "GyYuUrQqMLqQdDFgEecabBhHkKmsSAzZOvVxX"  # includes unused
_PATTERN_SYMBOL_TO_TYPE: dict[str, DatetimeFormattedPartTypeT] = {
    "G": "era",
    "y": "year",
    "Y": "year",
    "u": "year",
    "U": "year",
    "r": "year",
    "M": "month",
    "E": "weekday",
    "e": "weekday",
    "c": "weekday",
    "d": "day",
    "a": "day_period",
    "b": "day_period",
    "B": "day_period",
    "C": "day_period",
    "h": "hour",
    "H": "hour",
    "k": "hour",
    "K": "hour",
    "m": "minute",
    "s": "second",
    "S": "fraction_second_digits",
    "z": "time_zone_name",
    "Z": "time_zone_name",
    "O": "time_zone_name",
    "v": "time_zone_name",
    "V": "time_zone_name",
    "x": "time_zone_name",
    "X": "time_zone_name",
}
_PATTERN_FIELD_TO_TYPE: dict[icu.UDateTimePatternField, DatetimeFormattedPartTypeT] = {
    icu.UDateFormatField.ERA: "era",
    icu.UDateFormatField.YEAR: "year",
    icu.UDateFormatField.MONTH: "month",
    icu.UDateFormatField.DATE: "day",
    icu.UDateFormatField.HOUR_OF_DAY0: "hour",
    icu.UDateFormatField.HOUR_OF_DAY1: "hour",
    icu.UDateFormatField.MINUTE: "minute",
    icu.UDateFormatField.SECOND: "second",
    icu.UDateFormatField.FRACTIONAL_SECOND: "fraction_second_digits",
    icu.UDateFormatField.DAY_OF_WEEK: "weekday",
    icu.UDateFormatField.AM_PM: "day_period",
    icu.UDateFormatField.HOUR1: "hour",
    icu.UDateFormatField.HOUR0: "hour",
    icu.UDateFormatField.TIMEZONE: "time_zone_name",
    icu.UDateFormatField.EXTENDED_YEAR: "year",
    icu.UDateFormatField.TIMEZONE_RFC: "time_zone_name",
    icu.UDateFormatField.TIMEZONE_GENERIC: "time_zone_name",
    icu.UDateFormatField.STANDALONE_DAY: "weekday",
    icu.UDateFormatField.STANDALONE_MONTH: "month",
    icu.UDateFormatField.TIMEZONE_SPECIAL: "time_zone_name",
    icu.UDateFormatField.YEAR_NAME: "year",
    icu.UDateFormatField.AM_PM_MIDNIGHT_NOON: "day_period",
    icu.UDateFormatField.FLEXIBLE_DAY_PERIOD: "day_period",
}
_ICU_HOUR_CYCLE_TO_HOUR_CYCLE: dict[icu.UDateTimePatternField, HourCycleT] = {
    icu.UDateFormatHourCycle.HOUR_CYCLE_11: "h11",
    icu.UDateFormatHourCycle.HOUR_CYCLE_12: "h12",
    icu.UDateFormatHourCycle.HOUR_CYCLE_23: "h23",
    icu.UDateFormatHourCycle.HOUR_CYCLE_24: "h24",
}
_PATTERN_QUOTE = "'"

_COMPONENT_TO_JSON_MAP: dict[str, str] = {
    "day_period": "dayPeriod",
    "fraction_second_digits": "fractionalSecondDigits",
    "time_zone_name": "timeZoneName",
}
_TIMEZONE_NAME_TO_JSON_MAP: dict[str | None, str] = {
    "short_offset": "shortOffset",
    "long_offset": "longOffset",
    "short_generic": "shortGeneric",
    "long_generic": "longGeneric",
}
_SOURCE_TO_JSON_MAP: dict[str, str] = {
    "start_range": "startRange",
    "end_range": "endRange",
}


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class DateTimeFormatOptions:
    locale_matcher: LocaleMatcherT = "best fit"
    time_zone: str | None = None
    hour12: Hour12T | None = None
    hour_cycle: HourCycleT | None = None

    era: EraFormatT | None = None
    year: YearFormatT | None = None
    month: MonthFormatT | None = None
    weekday: WeekdayFormatT | None = None
    day: DayFormatT | None = None
    day_period: DayPeriodFormatT | None = None
    hour: HourFormatT | None = None
    minute: MinuteFormatT | None = None
    second: SecondFormatT | None = None
    fraction_second_digits: FractionSecondDigitsFormatT | None = None
    time_zone_name: TimezoneNameFormatT | None = None

    def to_json(self) -> dict[str, str | int]:
        return {
            k: v
            for k, v in (
                ("localeMatcher", self.locale_matcher),
                ("timeZone", self.time_zone),
                ("hour12", self.hour12),
                ("hourCycle", self.hour_cycle),

                ("era", self.era),
                ("year", self.year),
                ("month", self.month),
                ("weekday", self.weekday),
                ("day", self.day),
                ("dayPeriod", self.day_period),
                ("hour", self.hour),
                ("minute", self.minute),
                ("second", self.second),
                ("fractionalSecondDigits", self.fraction_second_digits),
                ("timeZoneName", _TIMEZONE_NAME_TO_JSON_MAP.get(self.time_zone_name, self.time_zone_name)),
            )
            if v is not None
        }


def _options_to_possible_skeletons(  # noqa: PLR0912, PLR0915
    generator: icu.DateTimePatternGenerator,
    options: DateTimeFormatOptions,
) -> Iterable[str]:
    skeleton_parts: list[str | tuple[str, ...]] = []

    # Note: The parts should be ordered from big to small.

    match options.era:
        case "short":
            skeleton_parts.append("G")
        case "long":
            skeleton_parts.append("GGGG")
        case "narrow":
            skeleton_parts.append("GGGGG")

    match options.year:
        case "numeric":
            skeleton_parts.append(("yyyy", "y"))
        case "2-digit":
            skeleton_parts.append("yy")

    match options.month:
        case "numeric":
            skeleton_parts.append("M")
        case "2-digit":
            skeleton_parts.append("MM")
        case "short":
            skeleton_parts.append("MMM")
        case "long":
            skeleton_parts.append("MMMM")
        case "narrow":
            skeleton_parts.append("MMMMM")

    match options.weekday:
        case "short":
            skeleton_parts.append("E")
        case "long":
            skeleton_parts.append("EEEE")
        case "narrow":
            skeleton_parts.append("EEEEE")

    match options.day:
        case "numeric":
            skeleton_parts.append("d")
        case "2-digit":
            skeleton_parts.append("dd")

    match options.day_period:
        case "short":
            skeleton_parts.append("B")
        case "long":
            skeleton_parts.append("BBBB")
        case "narrow":
            skeleton_parts.append("BBBBB")

    hour_cycle = options.hour_cycle
    if not hour_cycle:
        if options.hour and not options.hour12:
            hour_cycle = _ICU_HOUR_CYCLE_TO_HOUR_CYCLE[generator.getDefaultHourCycle()]
        elif options.hour12 is not None:
            match (options.hour12, generator.getDefaultHourCycle()):
                case (True, icu.UDateFormatHourCycle.HOUR_CYCLE_11):
                    hour_cycle = "h11"
                case (True, icu.UDateFormatHourCycle.HOUR_CYCLE_12):
                    hour_cycle = "h12"
                case (True, icu.UDateFormatHourCycle.HOUR_CYCLE_23):
                    hour_cycle = "h11"
                case (True, icu.UDateFormatHourCycle.HOUR_CYCLE_24):
                    hour_cycle = "h12"
                case (False, _):
                    hour_cycle = "h23"
    match (hour_cycle, options.hour):
        case ("h11", "numeric"):
            skeleton_parts.append("K")
        case ("h11", "2-digit"):
            skeleton_parts.append("KK")
        case ("h12", "numeric"):
            skeleton_parts.append("h")
        case ("h12", "2-digit"):
            skeleton_parts.append("hh")
        case ("h23", "numeric"):
            skeleton_parts.append("H")
        case ("h23", "2-digit"):
            skeleton_parts.append("HH")
        case ("h24", "numeric"):
            skeleton_parts.append("k")
        case ("h24", "2-digit"):
            skeleton_parts.append("kk")

    match options.minute:
        case "numeric":
            skeleton_parts.append("m")
        case "2-digit":
            skeleton_parts.append("mm")

    match options.second:
        case "numeric":
            skeleton_parts.append("s")
        case "2-digit":
            skeleton_parts.append("ss")

    if options.fraction_second_digits:
        skeleton_parts.append("S" * options.fraction_second_digits)

    match options.time_zone_name:
        case "short":
            skeleton_parts.append("z")
        case "long":
            skeleton_parts.append("zzzz")
        case "short_offset":
            skeleton_parts.append("Z")
        case "long_offset":
            skeleton_parts.append("ZZZZ")
        case "short_generic":
            skeleton_parts.append("v")
        case "long_generic":
            skeleton_parts.append("vvvv")

    def generate_skeletons(prefix: str, remaining: list[str | tuple[str, ...]]) -> Iterable[str]:
        if not remaining:
            yield prefix
            return

        next_bit = remaining[0]
        if isinstance(next_bit, tuple):
            for next_bit_variant in next_bit:
                yield from generate_skeletons(prefix + next_bit_variant, remaining[1:])
        else:
            yield from generate_skeletons(prefix + next_bit, remaining[1:])

    yield from generate_skeletons("", skeleton_parts)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _MatchedFormatPattern:
    skeleton: str
    pattern: str

    @override
    def __str__(self) -> str:
        return self.pattern


class FormatPatternNotFoundError(ValueError):
    pass


@dataclasses.dataclass(kw_only=True, frozen=True, slots=True)
class DateTimeFormattedPart:
    type: DatetimeFormattedPartTypeT
    value: str
    _pattern: str | None = None

    def to_json(self) -> dict[str, str]:
        return {
            "type": _COMPONENT_TO_JSON_MAP.get(self.type, self.type),
            "value": self.value,
            # note: _pattern is internal and not available in JavaScript
        }


@dataclasses.dataclass(kw_only=True, frozen=True, slots=True)
class DateTimeIntervalFormattedPart:
    type: DatetimeFormattedPartTypeT
    value: str
    source: Literal["start_range", "end_range", "shared"]

    def to_json(self) -> dict[str, str]:
        return {
            "type": _COMPONENT_TO_JSON_MAP.get(self.type, self.type),
            "value": self.value,
            "source": _SOURCE_TO_JSON_MAP.get(self.source, self.source),
        }


def _options_to_format_pattern(
    generator: icu.DateTimePatternGenerator,
    options: DateTimeFormatOptions,
) -> _MatchedFormatPattern:
    possible_skeletons = list(_options_to_possible_skeletons(generator, options))

    # Try a perfect match
    for skeleton in possible_skeletons:
        pattern = generator.getPatternForSkeleton(skeleton)
        if pattern:
            return _MatchedFormatPattern(
                skeleton=skeleton,
                pattern=pattern,
            )

    # Try to find best match
    if options.locale_matcher == "best fit":
        for skeleton in possible_skeletons:
            pattern = generator.getBestPattern(skeleton)
            if pattern:
                return _MatchedFormatPattern(
                    skeleton=skeleton,
                    pattern=pattern,
                )

    error = "Didn't find pattern for desired options"
    raise FormatPatternNotFoundError(error)


class DateTimeParseError(ValueError):
    pass


class DateTimeFormat:
    locale: Locale
    options: DateTimeFormatOptions

    def __init__(
        self,
        locale: Locale | str,
        options: DateTimeFormatOptions | DateTimeFormatOptionsDictT | None = None,
    ) -> None:
        if isinstance(locale, Locale):
            self.locale = locale
        else:
            self.locale = Locale(locale)
        if options is None:
            self.options = DateTimeFormatOptions()
        elif isinstance(options, DateTimeFormatOptions):
            self.options = options
        else:
            self.options = DateTimeFormatOptions(**options)

    @cached_property
    def _icu_datetime_pattern_generator(self) -> icu.DateTimePatternGenerator:
        return icu.DateTimePatternGenerator.createInstance(self.locale._icu_locale)

    @cached_property
    def _matched_pattern(self) -> _MatchedFormatPattern:
        return _options_to_format_pattern(self._icu_datetime_pattern_generator, self.options)

    @cached_property
    def _icu_pattern(self) -> str:
        return self._matched_pattern.pattern

    @cached_property
    def _tzinfo(self) -> zoneinfo.ZoneInfo | None:
        if not self.options.time_zone:
            return None

        return zoneinfo.ZoneInfo(self.options.time_zone)

    @cached_property
    def _icu_time_zone(self) -> icu.TimeZone | None:
        if not self.options.time_zone:
            return None

        return icu.TimeZone.createTimeZone(self.options.time_zone)

    @cached_property
    def _icu_date_format(self) -> icu.SimpleDateFormat:
        icu_date_format = icu.SimpleDateFormat(self._icu_pattern, self.locale._icu_locale)
        if self._icu_time_zone:
            icu_date_format.setTimeZone(self._icu_time_zone)
        return icu_date_format

    def format(self, datetime_: dt.datetime, /) -> str:
        return self._icu_date_format.format(datetime_)

    def parse(self, datetime_str: str, /) -> dt.datetime:
        # Ensure parsing is somewhat strict, otherwise it's pretty useless and produces
        # very strange results.
        # (see https://unicode-org.github.io/icu-docs/apidoc/released/icu4c/classicu_1_1DateFormat.html#ad40f9728b98ea7e29f30030533261118)
        self._icu_date_format.setLenient(False)
        # parse returns a float with the number of seconds since 1970-jan-01 UTC
        # see https://gitlab.pyicu.org/main/pyicu/-/blob/main/README.md?ref_type=heads#dates
        # So let's convert this to a datetime object in Python (adding the current timezone
        # back in so the datetime is tz aware).
        try:
            return dt.datetime.fromtimestamp(self._icu_date_format.parse(datetime_str)).astimezone(self._tzinfo)
        except icu.ICUError as e:
            raise DateTimeParseError from e

    def format_to_parts(self, datetime_: dt.datetime, /) -> Iterable[DateTimeFormattedPart]:
        # Sadly there is no formatToValue() function available inside the SimpleDateFormat class
        # ICU provides (formatToValue() could return a "formatted" object one could iterate
        # over to get the different parts). This means we need to parse the pattern ourselved here
        # and create the parts ourselves. Luckily we can adapt the ICU code for parsing the pattern
        # easily and thus still have a relatively sane implementation.
        # Based on https://github.com/unicode-org/icu/blob/6fb634d81d10dd4667fb3fbcd1f19d9b9b926e62/icu4c/source/i18n/smpdtfmt.cpp#L1060
        pattern = self._icu_pattern
        in_quote = False
        prev_char = ""
        pattern_length = len(pattern)
        count = 0
        i = 0
        literal_chars: list[str] = []
        while i < pattern_length:
            char = pattern[i]

            if char != prev_char and count > 0:
                yield DateTimeFormattedPart(
                    type=_PATTERN_SYMBOL_TO_TYPE.get(prev_char, "unknown"),
                    value=icu.SimpleDateFormat(prev_char * count, self.locale._icu_locale).format(datetime_),
                    _pattern=prev_char * count,
                )
                count = 0

            if char == _PATTERN_QUOTE:
                if (i + 1) < pattern_length and pattern[i + 1] == _PATTERN_QUOTE:
                    literal_chars.append(_PATTERN_QUOTE)
                    i += 1
                else:
                    in_quote = not in_quote
            elif not in_quote and char in _PATTERN_SYMBOLS:
                if literal_chars:
                    yield DateTimeFormattedPart(
                        type="literal",
                        value="".join(literal_chars),
                    )
                    literal_chars = []
                prev_char = char
                count += 1
            else:
                literal_chars.append(char)

            i += 1

        if count > 0:
            yield DateTimeFormattedPart(
                type=_PATTERN_SYMBOL_TO_TYPE.get(prev_char, "unknown"),
                value=icu.SimpleDateFormat(prev_char * count, self.locale._icu_locale).format(datetime_),
                _pattern=prev_char * count,
            )
            assert not literal_chars  # noqa: S101
        elif literal_chars:
            yield DateTimeFormattedPart(
                type="literal",
                value="".join(literal_chars),
            )

    @cached_property
    def _icu_dateinterval_format(self) -> icu.DateIntervalFormat:
        possible_skeletons = list(
            _options_to_possible_skeletons(self._icu_datetime_pattern_generator, self.options),
        )
        return icu.DateIntervalFormat.createInstance(possible_skeletons[0], self.locale._icu_locale)

    def format_range(
        self,
        start_datetime: dt.datetime,
        end_datetime: dt.datetime,
    ) -> str:
        icu_date_interval = icu.DateInterval(start_datetime, end_datetime)
        return self._icu_dateinterval_format.format(icu_date_interval)

    def format_range_to_parts(
        self,
        start_datetime: dt.datetime,
        end_datetime: dt.datetime,
    ) -> Iterable[DateTimeIntervalFormattedPart]:
        icu_date_interval = icu.DateInterval(start_datetime, end_datetime)
        formatted = self._icu_dateinterval_format.formatToValue(icu_date_interval)

        # Find spans of both datetimes (used to determine which parts have which source)
        span_start = _FormattedPartSpan.empty()
        span_end = _FormattedPartSpan.empty()
        for part in formatted:
            if part.getCategory() == icu.UFieldCategory.DATE_INTERVAL_SPAN:
                match part.getField():
                    case 0:
                        span_start = _FormattedPartSpan.from_constrained_fieldposition(part)
                    case 1:
                        span_end = _FormattedPartSpan.from_constrained_fieldposition(part)

        def source_of(span: _FormattedPartSpan) -> Literal["start_range", "end_range", "shared"]:
            if span in span_start:
                return "start_range"
            elif span in span_end:
                return "end_range"
            else:
                return "shared"

        # Break result string into parts
        result_string = str(formatted)
        last_end = 0
        for part in formatted:
            span = _FormattedPartSpan.from_constrained_fieldposition(part)
            if span.start > last_end:
                yield DateTimeIntervalFormattedPart(
                    type="literal",
                    value=result_string[last_end:span.start],
                    source=source_of(_FormattedPartSpan(start=last_end, end=span.start)),
                )

            if part.getCategory() == icu.UFieldCategory.DATE:
                yield DateTimeIntervalFormattedPart(
                    type=_PATTERN_FIELD_TO_TYPE.get(part.getField(), "unknown"),
                    value=result_string[span.start:span.end],
                    source=source_of(span),
                )

            last_end = span.end

        # Ensure we didn't miss anything at the end
        if last_end < len(result_string):
            yield DateTimeIntervalFormattedPart(
                type="literal",
                value=result_string[last_end:],
                source=source_of(_FormattedPartSpan(start=last_end, end=len(result_string))),
            )

    @override
    def __repr__(self) -> str:
        return f"DateTimeFormat(locale={self.locale!r}, options={self.options!r})"
