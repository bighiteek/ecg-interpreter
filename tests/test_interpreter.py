import math
import allure
import pytest

from ecg_interpreter.ecg.interpreter import interpret_ecg
from ecg_interpreter.models.ecg_data import ECGData, Rhythm, STSegment
from ecg_interpreter.models.interpretation import Diagnosis, Interpretation, Urgency


@allure.epic("Автоматическая интерпретация ЭКГ")
@allure.feature("Интерпретация одиночного измерения")
class TestInterpretEcg:

    @allure.story("Таблица решений: позитивные сценарии")
    @allure.title("Интерпретация ЭКГ возвращает ожидаемый диагноз и срочность")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.parametrize(
        "ecg_data, expected",
        [
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.NORMAL, "q_wave": False},
                Interpretation(Diagnosis.NORMAL, Urgency.NONE),
                id="normal",
            ),
            pytest.param(
                {"heart_rate": 50.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.NORMAL, "q_wave": False},
                Interpretation(Diagnosis.BRADYCARDIA, Urgency.PLANNED),
                id="bradycardia",
            ),
            pytest.param(
                {"heart_rate": 120.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.NORMAL, "q_wave": False},
                Interpretation(Diagnosis.TACHYCARDIA, Urgency.PLANNED),
                id="tachycardia",
            ),
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.IRREGULAR, "st_segment": STSegment.NORMAL, "q_wave": False},
                Interpretation(Diagnosis.ARRHYTHMIA, Urgency.PLANNED),
                id="arrhythmia",
            ),
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.NORMAL, "q_wave": True},
                Interpretation(Diagnosis.PREVIOUS_INFARCTION, Urgency.PLANNED),
                id="previous_infarction",
            ),
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.DEPRESSION, "q_wave": False},
                Interpretation(Diagnosis.ISCHEMIA, Urgency.PLANNED),
                id="ischemia",
            ),
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.ELEVATION, "q_wave": False},
                Interpretation(Diagnosis.SUSPECTED_INFARCTION, Urgency.URGENT),
                id="suspected_infarction",
            ),
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.ELEVATION, "q_wave": True},
                Interpretation(Diagnosis.INFARCTION, Urgency.URGENT),
                id="infarction",
            ),
        ],
        indirect=["ecg_data"],
    )
    def test_interpret_ecg_decision_table(self, ecg_data: ECGData, expected: Interpretation):
        with allure.step("Выполнить интерпретацию ЭКГ"):
            result = interpret_ecg(ecg_data)

        assert result == expected, (
            f"Для данных {ecg_data} ожидалась интерпретация {expected}, "
            f"но получено {result}"
        )

    @allure.story("Граничные значения ЧСС")
    @allure.title("Интерпретация ЭКГ корректно обрабатывает граничные значения ЧСС")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.parametrize(
        "ecg_data, expected",
        [
            pytest.param({"heart_rate": 0.0}, Interpretation(Diagnosis.BRADYCARDIA, Urgency.PLANNED), id="hr_0"),
            pytest.param({"heart_rate": 59.9}, Interpretation(Diagnosis.BRADYCARDIA, Urgency.PLANNED), id="hr_59.9"),
            pytest.param({"heart_rate": 60.0}, Interpretation(Diagnosis.NORMAL, Urgency.NONE), id="hr_60.0_min_normal"),
            pytest.param({"heart_rate": 100.0}, Interpretation(Diagnosis.NORMAL, Urgency.NONE), id="hr_100.0_max_normal"),
            pytest.param({"heart_rate": 100.1}, Interpretation(Diagnosis.TACHYCARDIA, Urgency.PLANNED), id="hr_100.1"),
            pytest.param({"heart_rate": 300.0}, Interpretation(Diagnosis.TACHYCARDIA, Urgency.PLANNED), id="hr_300.0_max"),
        ],
        indirect=["ecg_data"],
    )
    def test_interpret_ecg_heart_rate_boundaries(self, ecg_data: ECGData, expected: Interpretation):
        with allure.step(f"Выполнить интерпретацию ЭКГ с ЧСС={ecg_data.heart_rate}"):
            result = interpret_ecg(ecg_data)

        assert result == expected, (
            f"Для граничного ЧСС={ecg_data.heart_rate} ожидалось {expected}, получено {result}"
        )

    @allure.story("Приоритет диагностических правил")
    @allure.title("Более критичные патологии имеют приоритет над менее критичными")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.parametrize(
        "ecg_data, expected",
        [
            pytest.param(
                {"heart_rate": 130.0, "rhythm": Rhythm.IRREGULAR, "st_segment": STSegment.ELEVATION, "q_wave": True},
                Interpretation(Diagnosis.INFARCTION, Urgency.URGENT),
                id="infarction_over_arrhythmia_and_tachycardia",
            ),
            pytest.param(
                {"heart_rate": 45.0, "rhythm": Rhythm.IRREGULAR, "st_segment": STSegment.ELEVATION, "q_wave": False},
                Interpretation(Diagnosis.SUSPECTED_INFARCTION, Urgency.URGENT),
                id="suspected_infarction_over_arrhythmia_and_bradycardia",
            ),
            pytest.param(
                {"heart_rate": 120.0, "rhythm": Rhythm.IRREGULAR, "st_segment": STSegment.DEPRESSION, "q_wave": True},
                Interpretation(Diagnosis.ISCHEMIA, Urgency.PLANNED),
                id="ischemia_over_arrhythmia_and_q_wave",
            ),
            pytest.param(
                {"heart_rate": 45.0, "rhythm": Rhythm.IRREGULAR, "st_segment": STSegment.NORMAL, "q_wave": True},
                Interpretation(Diagnosis.ARRHYTHMIA, Urgency.PLANNED),
                id="arrhythmia_over_previous_infarction_and_bradycardia",
            ),
            pytest.param(
                {"heart_rate": 140.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.NORMAL, "q_wave": True},
                Interpretation(Diagnosis.PREVIOUS_INFARCTION, Urgency.PLANNED),
                id="previous_infarction_over_tachycardia",
            ),
        ],
        indirect=["ecg_data"],
    )
    def test_interpret_ecg_rule_priorities(self, ecg_data: ECGData, expected: Interpretation):
        with allure.step("Выполнить интерпретацию ЭКГ с комбинацией патологий"):
            result = interpret_ecg(ecg_data)

        assert result == expected, (
            f"Нарушен приоритет правил для {ecg_data}: ожидалось {expected}, получено {result}"
        )

    @allure.story("Негативные сценарии")
    @allure.title("Передача None вместо ECGData вызывает ValueError")
    @allure.severity(allure.severity_level.NORMAL)
    def test_interpret_ecg_none_raises_value_error(self):
        with allure.step("Вызвать interpret_ecg(None)"):
            with pytest.raises(ValueError, match="Данные ЭКГ не могут быть пустыми"):
                interpret_ecg(None)  # type: ignore[arg-type]

    @allure.story("Негативные сценарии")
    @allure.title("Невалидное значение ЧСС в interpret_ecg вызывает ValueError")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.parametrize(
        "ecg_data, expected_message",
        [
            pytest.param({"heart_rate": None}, "Значение ЧСС не может быть пустыми", id="hr_none"),
            pytest.param({"heart_rate": -1.0}, "Значение ЧСС не может быть отрицательным", id="hr_negative"),
            pytest.param({"heart_rate": 300.1}, "Значение ЧСС физиологически невозможно", id="hr_above_max"),
            pytest.param({"heart_rate": math.nan}, "Значение ЧСС должно быть конечным числом", id="hr_nan"),
            pytest.param({"heart_rate": math.inf}, "Значение ЧСС физиологически невозможно", id="hr_inf"),
        ],
        indirect=["ecg_data"],
    )
    def test_interpret_ecg_invalid_heart_rate_raises_value_error(self, ecg_data: ECGData, expected_message: str):
        with allure.step(f"Вызвать interpret_ecg с невалидным ЧСС={ecg_data.heart_rate}"):
            with pytest.raises(ValueError, match=expected_message):
                interpret_ecg(ecg_data)