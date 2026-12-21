import math
import allure
import pytest

from ecg_interpreter.ecg.heart_rate_analyser import (
    analyze_heart_rate,
    average_heart_rate,
    heart_rate_range,
)
from ecg_interpreter.models.interpretation import Diagnosis


@allure.epic("Автоматическая интерпретация ЭКГ")
@allure.feature("Анализ ЧСС")
class TestAnalyzeHeartRate:

    @allure.story("Позитивные сценарии и граничные значения")
    @allure.title("Анализ ЧСС корректно классифицирует валидные и граничные значения")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.parametrize(
        "heart_rate, expected",
        [
            pytest.param(0.0, Diagnosis.BRADYCARDIA, id="min_boundary_0.0"),
            pytest.param(0.1, Diagnosis.BRADYCARDIA, id="just_above_min_0.1"),
            pytest.param(45.0, Diagnosis.BRADYCARDIA, id="bradycardia_mid"),
            pytest.param(59.9, Diagnosis.BRADYCARDIA, id="bradycardia_upper_boundary_59.9"),
            pytest.param(60.0, Diagnosis.NORMAL, id="normal_lower_boundary_60.0"),
            pytest.param(60.1, Diagnosis.NORMAL, id="normal_just_above_lower_60.1"),
            pytest.param(75.0, Diagnosis.NORMAL, id="normal_mid"),
            pytest.param(99.9, Diagnosis.NORMAL, id="normal_just_below_upper_99.9"),
            pytest.param(100.0, Diagnosis.NORMAL, id="normal_upper_boundary_100.0"),
            pytest.param(100.1, Diagnosis.TACHYCARDIA, id="tachycardia_lower_boundary_100.1"),
            pytest.param(150.0, Diagnosis.TACHYCARDIA, id="tachycardia_mid"),
            pytest.param(299.9, Diagnosis.TACHYCARDIA, id="just_below_max_299.9"),
            pytest.param(300.0, Diagnosis.TACHYCARDIA, id="max_boundary_300.0"),
        ],
    )
    def test_analyze_heart_rate_valid(self, heart_rate: float, expected: Diagnosis):
        with allure.step(f"Проанализировать ЧСС={heart_rate}"):
            result = analyze_heart_rate(heart_rate)

        assert result == expected, (
            f"Для ЧСС={heart_rate} ожидался диагноз {expected}, получено {result}"
        )

    @allure.story("Негативные сценарии")
    @allure.title("Невалидное значение ЧСС вызывает ValueError")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.parametrize(
        "heart_rate, expected_message",
        [
            pytest.param(None, "Значение ЧСС не может быть пустыми", id="none_value"),
            pytest.param(-0.1, "Значение ЧСС не может быть отрицательным", id="negative_boundary_-0.1"),
            pytest.param(-50.0, "Значение ЧСС не может быть отрицательным", id="negative_value"),
            pytest.param(300.1, "Значение ЧСС физиологически невозможно", id="above_max_boundary_300.1"),
            pytest.param(500.0, "Значение ЧСС физиологически невозможно", id="far_above_max"),
            pytest.param(math.nan, "Значение ЧСС должно быть конечным числом", id="nan_value"),
            pytest.param(math.inf, "Значение ЧСС физиологически невозможно", id="pos_inf_value"),
            pytest.param(-math.inf, "Значение ЧСС не может быть отрицательным", id="neg_inf_value"),
        ],
    )
    def test_analyze_heart_rate_invalid_raises_value_error(self, heart_rate, expected_message: str):
        with allure.step(f"Вызвать analyze_heart_rate({heart_rate})"):
            with pytest.raises(ValueError, match=expected_message):
                analyze_heart_rate(heart_rate)


@allure.epic("Автоматическая интерпретация ЭКГ")
@allure.feature("Агрегация данных ЧСС")
class TestAverageHeartRate:

    @allure.story("Позитивные сценарии")
    @allure.title("Среднее значение ЧСС вычисляется корректно")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.parametrize(
        "heart_rates, expected",
        [
            pytest.param([75.0], 75.0, id="single_measurement"),
            pytest.param([60.0, 60.0, 60.0], 60.0, id="equal_values"),
            pytest.param([60.0, 80.0, 100.0], 80.0, id="symmetric_values"),
            pytest.param([60.1, 70.2, 80.3], 70.2, id="float_precision"),
            pytest.param([0.0, 300.0], 150.0, id="boundary_min_and_max"),
        ],
    )
    def test_average_heart_rate_valid(self, make_dataset, heart_rates: list[float], expected: float):
        dataset = make_dataset(heart_rates)

        with allure.step(f"Вычислить среднее ЧСС для {heart_rates}"):
            result = average_heart_rate(dataset)

        assert result == pytest.approx(expected), (
            f"Для ЧСС={heart_rates} ожидалось среднее {expected}, получено {result}"
        )

    @allure.story("Негативные сценарии")
    @allure.title("Пустой список измерений вызывает ValueError в average_heart_rate")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.parametrize(
        "dataset",
        [
            pytest.param([], id="empty_list"),
            pytest.param(None, id="none_dataset"),
        ],
    )
    def test_average_heart_rate_empty_raises_value_error(self, dataset):
        with allure.step(f"Вызвать average_heart_rate({dataset})"):
            with pytest.raises(ValueError, match="Список измерений не может быть пустым"):
                average_heart_rate(dataset)


@allure.epic("Автоматическая интерпретация ЭКГ")
@allure.feature("Агрегация данных ЧСС")
class TestHeartRateRange:

    @allure.story("Позитивные сценарии")
    @allure.title("Диапазон (min, max) ЧСС вычисляется корректно")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.parametrize(
        "heart_rates, expected",
        [
            pytest.param([75.0], (75.0, 75.0), id="single_measurement"),
            pytest.param([80.0, 80.0, 80.0], (80.0, 80.0), id="equal_values"),
            pytest.param([110.0, 55.0, 75.0, 95.0], (55.0, 110.0), id="unsorted_values"),
            pytest.param([0.0, 150.0, 300.0], (0.0, 300.0), id="boundary_min_and_max"),
        ],
    )
    def test_heart_rate_range_valid(self, make_dataset, heart_rates: list[float], expected: tuple[float, float]):
        dataset = make_dataset(heart_rates)

        with allure.step(f"Вычислить диапазон ЧСС для {heart_rates}"):
            result = heart_rate_range(dataset)

        assert result == expected, (
            f"Для ЧСС={heart_rates} ожидался диапазон {expected}, получено {result}"
        )

    @allure.story("Негативные сценарии")
    @allure.title("Пустой список измерений вызывает ValueError с понятным сообщением в heart_rate_range")
    @allure.severity(allure.severity_level.NORMAL)
    def test_heart_rate_range_empty_raises_value_error(self):
        with allure.step("Вызвать heart_rate_range([])"):
            with pytest.raises(ValueError, match="Список измерений не может быть пустым"):
                heart_rate_range([])