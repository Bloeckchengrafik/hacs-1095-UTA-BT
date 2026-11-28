"""Device parameters under function property D1.

The frames and replies are the ones exchanged with a 1095 UTA-BT (firmware
1.3.1) configured as room temperature control with underfloor heating.
No BLE is used.
"""

import pytest

from custom_components.busch_jaeger_1095_bt import protocol as bt

# Reply to reading index 1: FurtherIndexesAvailable, value 22.5 C.
REPLY_COMFORT = "830102001500110004600201fff00b02c900d10201050001010c65"
# Reply to reading index 16, the last one: OperationSucceeded.
REPLY_LAST = "830102001400110004600201fff00a02c900d100010400011001"
# Reply to writing index 1: no value, service 81.
REPLY_WRITE = "830102001300110004600201fff00902c900d1028103000101"


def test_read_frame_mirrors_output_read():
    assert bt.parameter_read(1).hex() == "11000400fff002010902c700d1000103000101"
    assert bt.parameter_read(13)[-1] == 13
    with pytest.raises(ValueError):
        bt.parameter_read(0)


def test_write_frames_match_hardware():
    # Comfort setpoint 22.0 C, LED night 10 %, PWM period 1200 s.
    assert bt.parameter_write(1, bt.encode_parameter(1, 22.0))[9:].hex() == (
        "02c700d10081050001010c4c"
    )
    assert bt.parameter_write(10, bt.encode_parameter(10, 10))[9:].hex() == (
        "02c700d100810400010a1a"
    )
    assert bt.parameter_write(13, bt.encode_parameter(13, 1200))[9:].hex() == (
        "02c700d100810500010d04b0"
    )


def test_replies_are_function_replies():
    reply = bt.function_reply(bytes.fromhex(REPLY_COMFORT))
    assert (reply["property"], reply["service"], reply["datapoint_index"]) == ("0xd1", "0x01", 1)
    assert reply["result_name"] == "FurtherIndexesAvailable"
    assert bt.decode_parameter(1, bytes.fromhex(reply["value"])) == 22.5
    assert bt.function_reply(bytes.fromhex(REPLY_LAST))["result_code"] == 0
    written = bt.function_reply(bytes.fromhex(REPLY_WRITE))
    assert (written["service"], written["value"]) == ("0x81", "")


def test_decode_observed_values():
    assert bt.decode_parameter(2, bytes.fromhex("076c")) == 19.0
    assert bt.decode_parameter(3, bytes.fromhex("0000")) == 0.0
    assert bt.decode_parameter(5, bytes.fromhex("0ddc")) == 30.0
    assert bt.decode_parameter(6, bytes.fromhex("03e8")) == 10.0
    assert bt.decode_parameter(9, bytes.fromhex("ff")) == 100
    assert bt.decode_parameter(11, bytes.fromhex("05")) == "never"
    assert bt.decode_parameter(13, bytes.fromhex("0708")) == 1800
    assert bt.decode_parameter(14, bytes.fromhex("4d")) == 30
    assert bt.decode_parameter(15, bytes.fromhex("01")) == 1  # option not mapped
    assert bt.decode_parameter(7, bytes.fromhex("0578")) == bytes.fromhex("0578")


def test_encode_round_trips_and_limits():
    for index, value in ((1, 22.5), (2, 19.0), (3, -0.5), (5, 30.0), (14, 30), (13, 1800)):
        assert bt.decode_parameter(index, bt.encode_parameter(index, value)) == value
    assert bt.encode_parameter(14, 30) == bytes.fromhex("4d")
    assert bt.encode_knx_float(-0.5) == bytes.fromhex("87ce")
    with pytest.raises(ValueError):
        bt.encode_parameter(1, 31.0)
    with pytest.raises(ValueError):
        bt.encode_parameter(13, 300)
    with pytest.raises(ValueError):
        bt.encode_parameter(12, 1)  # choice: raw bytes only
    with pytest.raises(ValueError):
        bt.encode_parameter(99, 1)
