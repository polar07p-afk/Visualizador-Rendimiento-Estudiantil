import reflex as rx
import logging
from ..services.mongo_service import MongoService
from app.constants import (
    GRADE_SUBJECTS,
    SUBJECT_MAPPING,
    SUBJECT_NAMES,
    normalize_string,
)

logger = logging.getLogger(__name__)


class StudentState(rx.State):
    students: list[dict] = []
    current_student_index: int = 0
    student_grades_data: dict = {}
    current_average: float = 0.0
    section_average: float = 0.0
    section_averages_by_area: dict[str, float] = {}
    is_loading: bool = False
    is_initialized: bool = False
    available_grades: list[int] = []
    available_sections: list[str] = []
    selected_grade: str = ""
    selected_section: str = ""

    @rx.var
    def current_student(self) -> dict:
        """Get the currently selected student object."""
        if 0 <= self.current_student_index < len(self.students):
            return self.students[self.current_student_index]
        return {}

    @rx.var
    def is_high_school(self) -> bool:
        """Check if student is in grade 9 or higher."""
        if not self.current_student:
            return False
        try:
            g_val = self.current_student.get("estudiante_grado", 0)
            if isinstance(g_val, str) and (not g_val.isdigit()):
                return False
            g = int(g_val)
            return g >= 9
        except (ValueError, TypeError) as e:
            logger.exception(f"Error checking high school status: {e}")
            return False

    @rx.var
    def average_literal(self) -> str:
        """Convert numeric average back to literal for primary/initial."""
        val = self.current_average
        if val >= 4.5:
            return "A"
        elif val >= 3.5:
            return "B"
        elif val >= 2.5:
            return "C"
        elif val >= 1.5:
            return "D"
        elif val > 0:
            return "E"
        return "-"

    @rx.var
    def total_students(self) -> int:
        return len(self.students)

    @rx.var
    def has_students(self) -> bool:
        return len(self.students) > 0

    @rx.var
    def student_name(self) -> str:
        student = self.current_student
        if not student:
            return "No Student Selected"
        return f"{student.get('estudiante_nombres', '')} {student.get('estudiante_apellidos', '')}"

    @rx.var
    def student_info_str(self) -> str:
        student = self.current_student
        if not student:
            return ""
        return f"Grado: {student.get('estudiante_grado')} | Sección: {student.get('estudiante_seccion')} | Cédula: {student.get('estudiante_cedula')}"

    @rx.var
    def student_photo_url(self) -> str:
        """Generate a consistent avatar URL for the student using DiceBear."""
        if not self.current_student:
            return ""
        seed = self.current_student.get("estudiante_cedula", "default")
        return f"https://api.dicebear.com/9.x/notionists/svg?seed={seed}"

    @rx.var
    def student_select_options(self) -> list[str]:
        """Options for the student selector dropdown."""
        return [
            f"{s.get('estudiante_nombres')} {s.get('estudiante_apellidos')} ({s.get('estudiante_cedula')})"
            for s in self.students
        ]

    @rx.event
    def select_student_by_option(self, option: str):
        """Handle selection from dropdown."""
        if not option:
            return
        try:
            cedula = option.split("(")[-1].replace(")", "")
            for i, s in enumerate(self.students):
                if s.get("estudiante_cedula") == cedula:
                    self.current_student_index = i
                    return StudentState.load_current_student_grades
        except Exception as e:
            logger.exception(f"Error selecting student: {e}")

    @rx.var
    def bar_chart_data(self) -> list[dict]:
        """
        Prepare data for the comparative bar chart (Student vs Section).
        Uses abbreviation for labels and predefined order from constants.
        Includes ALL subjects defined for the grade, filling 0 if no grade.
        """
        if not self.students or self.current_student_index < 0:
            return []
        current_student = self.students[self.current_student_index]
        grade_raw = str(current_student.get("estudiante_grado", ""))
        target_subjects = GRADE_SUBJECTS.get(grade_raw, [])
        if not target_subjects:
            return self._get_fallback_chart_data()
        student_grades_map = {}
        areas_dict = self.student_grades_data.get("areas_de_formacion", {})
        grade_map = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}
        for db_name, area_data in areas_dict.items():
            norm_name = normalize_string(db_name)
            abbr = SUBJECT_MAPPING.get(norm_name)
            if abbr and isinstance(area_data, dict):
                s_total = 0
                s_count = 0
                momento = area_data.get("primer_momento")
                if isinstance(momento, dict):
                    actividades = momento.get("actividades", [])
                    if isinstance(actividades, list):
                        for act in actividades:
                            g = act.get("calificacion", "").upper().strip()
                            if g in grade_map:
                                s_total += grade_map[g]
                                s_count += 1
                if s_count > 0:
                    student_grades_map[abbr] = round(s_total / s_count, 2)
        section_averages_map = {}
        for db_name, avg in self.section_averages_by_area.items():
            norm_name = normalize_string(db_name)
            abbr = SUBJECT_MAPPING.get(norm_name)
            if abbr:
                section_averages_map[abbr] = avg
        data = []
        for abbr in target_subjects:
            full_name = SUBJECT_NAMES.get(abbr, abbr)
            student_val = student_grades_map.get(abbr, 0.0)
            section_val = section_averages_map.get(abbr, 0.0)
            data.append(
                {
                    "name": abbr,
                    "full_name": full_name,
                    "Estudiante": float(student_val),
                    "Sección": float(section_val),
                }
            )
        return data

    def _get_fallback_chart_data(self) -> list[dict]:
        """Legacy method for when grade definition is missing."""
        data = []
        grade_map = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}
        areas_dict = self.student_grades_data.get("areas_de_formacion", {})
        for area_name, area_data in areas_dict.items():
            if not isinstance(area_data, dict):
                continue
            norm_name = normalize_string(area_name)
            abbr = SUBJECT_MAPPING.get(norm_name, area_name[:3].upper())
            s_total = 0
            s_count = 0
            momento = area_data.get("primer_momento")
            if isinstance(momento, dict):
                actividades = momento.get("actividades", [])
                if isinstance(actividades, list):
                    for act in actividades:
                        grade = act.get("calificacion", "").upper().strip()
                        if grade in grade_map:
                            s_total += grade_map[grade]
                            s_count += 1
            if s_count > 0:
                student_avg = round(s_total / s_count, 2)
                section_avg = self.section_averages_by_area.get(area_name, 0.0)
                data.append(
                    {
                        "name": abbr,
                        "full_name": area_name,
                        "Estudiante": float(student_avg),
                        "Sección": float(section_avg),
                    }
                )
        data.sort(key=lambda x: x["Estudiante"], reverse=True)
        return data[:8]

    @rx.var
    def detailed_grades(self) -> list[dict]:
        """
        Flatten grades for the detailed table.
        Structure: [{'area': 'MAT', 'activity': 'Exam', 'grade': 'A', 'score': 5}, ...]
        """
        data = []
        grade_map = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}
        areas = self.student_grades_data.get("areas_de_formacion", {})

        @rx.event
        def get_area_sort_key(item):
            name = normalize_string(item[0])
            abbr = SUBJECT_MAPPING.get(name, "")
            if not abbr:
                return 999
            if self.students and self.current_student_index >= 0:
                current_student = self.students[self.current_student_index]
                grade_raw = str(current_student.get("estudiante_grado", ""))
                order_list = GRADE_SUBJECTS.get(grade_raw, [])
                if abbr in order_list:
                    return order_list.index(abbr)
            return 999

        sorted_areas = sorted(areas.items(), key=get_area_sort_key)
        for area_name, area_data in sorted_areas:
            if not isinstance(area_data, dict):
                continue
            norm_name = normalize_string(area_name)
            abbr = SUBJECT_MAPPING.get(norm_name, area_name)
            momento = area_data.get("primer_momento")
            if isinstance(momento, dict):
                actividades = momento.get("actividades", [])
                if isinstance(actividades, list):
                    for act in actividades:
                        grade = act.get("calificacion", "").upper().strip()
                        score = grade_map.get(grade, 0)
                        desc = act.get(
                            "descripcion", act.get("nombre", "Sin descripción")
                        )
                        data.append(
                            {
                                "area": abbr,
                                "activity": desc,
                                "grade": grade if grade else "-",
                                "score": score,
                            }
                        )
        return data

    @rx.var
    def area_chart_data(self) -> list[dict]:
        """
        Data for the area chart showing performance trends/profile.
        Uses the same logic as bar chart but formatted for a single series trend.
        """
        return [
            {"name": item["name"], "Puntaje": item["Estudiante"]}
            for item in self.bar_chart_data
        ]

    @rx.var
    def primary_literals_data(self) -> list[dict]:
        """
        Get data for primary/initial view (Literals only).
        Returns list of {name: str, literal: str, score: int}
        """
        from app.constants import SUBJECTS_PRIMARY, SUBJECTS_INITIAL

        data = []
        is_initial = False
        try:
            g_val = self.current_student.get("estudiante_grado", 0)
            if str(g_val) in ["0", "Inicial"] or (isinstance(g_val, int) and g_val < 1):
                is_initial = True
        except Exception as e:
            logger.exception(f"Error determining if student is in initial grade: {e}")
            pass
        target_subjects = SUBJECTS_INITIAL if is_initial else SUBJECTS_PRIMARY
        areas_dict = self.student_grades_data.get("areas_de_formacion", {})
        grade_map = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}
        found_grades = {}
        for area_name, area_data in areas_dict.items():
            if not isinstance(area_data, dict):
                continue
            s_total = 0
            s_count = 0
            momento = area_data.get("primer_momento")
            if isinstance(momento, dict):
                actividades = momento.get("actividades", [])
                if isinstance(actividades, list):
                    for act in actividades:
                        g = act.get("calificacion", "").upper().strip()
                        if g in grade_map:
                            s_total += grade_map[g]
                            s_count += 1
            if s_count > 0:
                avg = s_total / s_count
                lit = "E"
                if avg >= 4.5:
                    lit = "A"
                elif avg >= 3.5:
                    lit = "B"
                elif avg >= 2.5:
                    lit = "C"
                elif avg >= 1.5:
                    lit = "D"
                norm_key = normalize_string(area_name)
                found_grades[norm_key] = lit
        for subject in target_subjects:
            norm_subj = normalize_string(subject)
            literal = "-"
            if norm_subj in found_grades:
                literal = found_grades[norm_subj]
            else:
                for k, v in found_grades.items():
                    if k in norm_subj or norm_subj in k:
                        literal = v
                        break
            data.append({"name": subject, "literal": literal})
        return data

    @rx.event
    async def load_students(self):
        """Load students based on current filters."""
        self.is_loading = True
        yield
        service = MongoService()
        self.available_grades = service.get_grades()
        grado_val = None
        if self.selected_grade and str(self.selected_grade) != "Todos":
            try:
                val_str = str(self.selected_grade).strip()
                if val_str:
                    grado_val = int(val_str)
            except (ValueError, TypeError) as e:
                logger.exception(
                    f"Invalid grade value for conversion: {self.selected_grade}. Error: {e}"
                )
                grado_val = None
        seccion_val = (
            self.selected_section
            if self.selected_section and self.selected_section != "Todas"
            else None
        )
        logger.info(
            f"Loading students with filters - Grade: {grado_val}, Section: {seccion_val}"
        )
        if grado_val is not None:
            self.available_sections = service.get_sections(grado=grado_val)
        else:
            self.available_sections = []
        self.students = service.get_students(grado=grado_val, seccion=seccion_val)
        logger.info(f"Loaded {len(self.students)} students")
        if self.students:
            self.current_student_index = 0
            await self.load_current_student_grades()
        else:
            self.current_student_index = -1
            self.student_grades_data = {}
            self.current_average = 0.0
            self.section_average = 0.0
            self.section_averages_by_area = {}
        self.is_initialized = True
        self.is_loading = False

    @rx.event
    async def set_grade_filter(self, value: str):
        """Set grade filter and reset section."""
        self.selected_grade = value
        self.selected_section = ""
        yield
        async for event in self.load_students():
            yield event

    @rx.event
    async def set_section_filter(self, value: str):
        """Set section filter."""
        self.selected_section = value
        yield
        async for event in self.load_students():
            yield event

    @rx.event
    async def load_current_student_grades(self):
        """Fetch grades and stats for the current student."""
        if not self.students or self.current_student_index < 0:
            return
        student = self.students[self.current_student_index]
        cedula = student.get("estudiante_cedula")
        grado = student.get("estudiante_grado")
        seccion = student.get("estudiante_seccion")
        logger.info(f"Loading grades for {cedula} (Grado: {grado}, Seccion: {seccion})")
        if cedula:
            service = MongoService()
            self.student_grades_data = service.get_student_grades(cedula)
            self.current_average = service.calculate_average(self.student_grades_data)
            if grado and seccion:
                self.section_average = service.get_section_average(grado, seccion)
                self.section_averages_by_area = service.get_section_averages_by_area(
                    grado, seccion
                )
            else:
                self.section_average = 0.0
                self.section_averages_by_area = {}
        else:
            self.student_grades_data = {}
            self.current_average = 0.0
            self.section_average = 0.0
            self.section_averages_by_area = {}

    @rx.event
    def next_student(self):
        """Move to the next student."""
        if self.students and self.current_student_index < len(self.students) - 1:
            self.current_student_index += 1
            return StudentState.load_current_student_grades

    @rx.event
    def prev_student(self):
        """Move to the previous student."""
        if self.students and self.current_student_index > 0:
            self.current_student_index -= 1
            return StudentState.load_current_student_grades