import math
import allure
import pytest

from ecg_interpreter.ecg.risk_analyser import risk_score
from ecg_interpreter.models.ecg_data import ECGData, Rhythm, STSegment


@allure.epic("Автоматическая интерпретация ЭКГ")
@allure.feature("Расчет показателя риска")
class TestRiskScore:

    @allure.story("Позитивные сценарии по спецификации формулы")
    @allure.title("Расчет риска соответствует формуле: (base + hr_component) * multiplier")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.parametrize(
        "ecg_data, expected",
        [
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.NORMAL, "q_wave": False},
                (0.0 + 0.0) * 1.0,
                id="normal_hr_normal",
            ),
            pytest.param(
                {"heart_rate": 50.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.NORMAL, "q_wave": False},
                (25.0 + 5.0) * 1.2,
                id="bradycardia",
            ),
            pytest.param(
                {"heart_rate": 120.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.NORMAL, "q_wave": False},
                (25.0 + 5.0) * 1.2,
                id="tachycardia",
            ),
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.IRREGULAR, "st_segment": STSegment.NORMAL, "q_wave": False},
                (25.0 + 0.0) * 1.4,
                id="arrhythmia_normal_hr",
            ),
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.NORMAL, "q_wave": True},
                (25.0 + 0.0) * 1.45,
                id="previous_infarction_normal_hr",
            ),
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.DEPRESSION, "q_wave": False},
                (25.0 + 0.0) * 1.5,
                id="ischemia_normal_hr",
            ),
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.ELEVATION, "q_wave": False},
                (80.0 + 0.0) * 1.8,
                id="suspected_infarction_normal_hr",
            ),
            pytest.param(
                {"heart_rate": 75.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.ELEVATION, "q_wave": True},
                (80.0 + 0.0) * 2.0,
                id="infarction_normal_hr",
            ),
            pytest.param(
                {"heart_rate": 130.0, "rhythm": Rhythm.REGULAR, "st_segment": STSegment.ELEVATION, "q_wave": True},
                (80.0 + 5.0) * 2.0,
                id="infarction_with_tachycardia",
            ),
        ],
        indirect=["ecg_data"],
    )
    def test_risk_score_calculation(self, ecg_data: ECGData, expected: float):
        with allure.step(f"Рассчитать показатель риска для {ecg_data}"):
            result = risk_score(ecg_data)

        assert result == pytest.approx(expected), (
            f"Для {ecg_data} по формуле (base + hr_component) * multiplier ожидался риск {expected}, "
            f"но получено {result}"
        )

    @allure.story("Негативные сценарии")
    @allure.title("Передача None в risk_score вызывает ValueError")
    @allure.severity(allure.severity_level.NORMAL)
    def test_risk_score_none_raises_value_error(self):
        with allure.step("Вызвать risk_score(None)"):
            with pytest.raises(ValueError, match="Данные ЭКГ не могут быть пустыми"):
                risk_score(None)  # type: ignore[arg-type]

    @allure.story("Негативные сценарии")
    @allure.title("Невалидное значение ЧСС в risk_score вызывает ValueError даже при инфаркте")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.parametrize(
        "ecg_data, expected_message",
        [
            pytest.param({"heart_rate": None}, "Значение ЧСС не может быть пустыми", id="hr_none"),
            pytest.param(
                {"heart_rate": -10.0, "st_segment": STSegment.ELEVATION, "q_wave": True},
                "Значение ЧСС не может быть отрицательным",
                id="hr_negative_with_infarction",
            ),
            pytest.param({"heart_rate": 300.1}, "Значение ЧСС физиологически невозможно", id="hr_above_max"),
            pytest.param({"heart_rate": math.nan}, "Значение ЧСС должно быть конечным числом", id="hr_nan"),
        ],
        indirect=["ecg_data"],
    )
    def test_risk_score_invalid_heart_rate_raises_value_error(self, ecg_data: ECGData, expected_message: str):
        with allure.step(f"Вызвать risk_score с невалидным ЧСС={ecg_data.heart_rate}"):
            with pytest.raises(ValueError, match=expected_message):
                risk_score(ecg_data)