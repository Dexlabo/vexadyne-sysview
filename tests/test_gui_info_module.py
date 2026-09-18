"""Compact info module presents clocks directly above utilization values."""

from types import SimpleNamespace

from trcc.ui.gui.uc_info_module import UCInfoModule


def test_usage_boxes_show_their_matching_clock_above_percentages(qtbot) -> None:
    module = UCInfoModule()
    qtbot.addWidget(module)

    module.update_from_metrics(SimpleNamespace(
        cpu_temp=57.0,
        gpu_temp=49.0,
        cpu_percent=31.0,
        gpu_usage=64.0,
        cpu_freq=4825.0,
        gpu_clock=1875.0,
        readings={},
    ))

    cpu_usage = module._sensor_boxes['cpu_percent']
    gpu_usage = module._sensor_boxes['gpu_usage']
    assert cpu_usage.name_label.text() == 'CPU Usage'
    assert cpu_usage.detail_label.text() == '4825 MHz'
    assert cpu_usage.value_label.text() == '31%'
    assert gpu_usage.name_label.text() == 'GPU Usage'
    assert gpu_usage.detail_label.text() == '1875 MHz'
    assert gpu_usage.value_label.text() == '64%'


def test_usage_boxes_show_unavailable_clock_as_placeholder(qtbot) -> None:
    module = UCInfoModule()
    qtbot.addWidget(module)

    module.update_from_metrics(SimpleNamespace(
        cpu_temp=57.0,
        gpu_temp=49.0,
        cpu_percent=31.0,
        gpu_usage=64.0,
        cpu_freq=0.0,
        gpu_clock=None,
        readings={},
    ))

    assert module._sensor_boxes['cpu_percent'].detail_label.text() == '--'
    assert module._sensor_boxes['gpu_usage'].detail_label.text() == '--'
