import os
import logging
from pymongo import MongoClient
from typing import Optional
from app.constants import SUBJECT_MAPPING, normalize_string

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MongoService:
    _instance = None
    _client = None
    _db = None
    GRADE_MAP = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MongoService, cls).__new__(cls)
        return cls._instance

    def connect(self):
        if not self._client:
            uri = os.getenv("MONGODB_URI")
            if not uri:
                logger.error("MONGODB_URI environment variable not set")
                return
            try:
                self._client = MongoClient(uri)
                self._db = self._client.get_database("enderavila")
                logger.info("Connected to MongoDB successfully")
            except Exception as e:
                logger.exception(f"Failed to connect to MongoDB: {e}")

    def get_students(
        self, limit: int = 0, grado: int | None = None, seccion: str | None = None
    ) -> list[dict]:
        """
        Fetch students from the '2025-2026' collection.
        Returns a list of student dictionaries.
        Optionally filter by grade and section.
        """
        self.connect()
        if self._db is None:
            return []
        try:
            collection = self._db.get_collection("2025-2026")
            projection = {
                "estudiante_nombres": 1,
                "estudiante_apellidos": 1,
                "estudiante_cedula": 1,
                "estudiante_grado": 1,
                "estudiante_seccion": 1,
                "estudiante_genero": 1,
                "_id": 0,
            }
            query = {}
            if grado is not None:
                try:
                    query["estudiante_grado"] = int(grado)
                except (ValueError, TypeError) as e:
                    logger.exception(
                        f"Invalid grade type passed to get_students: {grado}. Error: {e}"
                    )
                    query["estudiante_grado"] = grado
            if seccion:
                query["estudiante_seccion"] = seccion
            logger.info(f"Fetching students with query: {query}, limit: {limit}")
            cursor = collection.find(query, projection).sort("estudiante_apellidos", 1)
            if limit > 0:
                cursor = cursor.limit(limit)
            results = list(cursor)
            logger.info(f"Found {len(results)} students matching query")
            return results
        except Exception as e:
            logger.exception(f"Error fetching students: {e}")
            return []

    def get_grades(self) -> list[int]:
        """Fetch all distinct grades available. Handles mixed types safely."""
        self.connect()
        if self._db is None:
            return []
        try:
            collection = self._db.get_collection("2025-2026")
            grades = collection.distinct("estudiante_grado")
            valid_grades = set()
            for g in grades:
                if g is None:
                    continue
                try:
                    val = int(str(g).strip())
                    valid_grades.add(val)
                except (ValueError, TypeError) as e:
                    logger.exception(f"Skipping invalid grade value '{g}': {e}")
                    continue
            return sorted(list(valid_grades))
        except Exception as e:
            logger.exception(f"Error fetching grades: {e}")
            return []

    def get_sections(self, grado: int | None = None) -> list[str]:
        """Fetch available sections, optionally filtered by grade."""
        self.connect()
        if self._db is None:
            return []
        try:
            collection = self._db.get_collection("2025-2026")
            query = {}
            if grado is not None:
                try:
                    query["estudiante_grado"] = int(grado)
                except (ValueError, TypeError) as e:
                    logger.exception(
                        f"Invalid grade type passed to get_sections: {grado}. Error: {e}"
                    )
                    query["estudiante_grado"] = grado
            logger.info(f"Fetching sections with query: {query}")
            sections = collection.distinct("estudiante_seccion", query)
            result = sorted([s for s in sections if s])
            logger.info(f"Found sections: {result}")
            return result
        except Exception as e:
            logger.exception(f"Error fetching sections: {e}")
            return []

    def get_student_grades(self, cedula: str) -> dict:
        """
        Fetch grades for a specific student from 'calificaciones_inic_prim'.
        """
        self.connect()
        if self._db is None:
            return {}
        try:
            collection = self._db.get_collection("calificaciones_inic_prim")
            grades = collection.find_one({"estudiante_cedula": cedula}, {"_id": 0})
            return grades if grades else {}
        except Exception as e:
            logger.exception(f"Error fetching grades for cedula {cedula}: {e}")
            return {}

    def calculate_average(self, grades_data: dict) -> float:
        """
        Calculate the average grade for a student based on their grades document.
        Iterates through all areas and activities.
        """
        if not grades_data or "areas_de_formacion" not in grades_data:
            return 0.0
        total_points = 0
        count = 0
        areas = grades_data.get("areas_de_formacion", {})
        for area_name, area_data in areas.items():
            if not isinstance(area_data, dict):
                continue
            momento = area_data.get("primer_momento")
            if not isinstance(momento, dict):
                continue
            actividades = momento.get("actividades", [])
            if not isinstance(actividades, list):
                continue
            for activity in actividades:
                calificacion = activity.get("calificacion", "").upper().strip()
                if calificacion in self.GRADE_MAP:
                    total_points += self.GRADE_MAP[calificacion]
                    count += 1
        return round(total_points / count, 2) if count > 0 else 0.0

    def _get_cedulas_for_section(self, grado: int | str, seccion: str) -> list[str]:
        """
        Helper to get all cedulas for students in a specific grade/section.
        Queries the '2025-2026' collection first.
        """
        self.connect()
        if self._db is None:
            return []
        try:
            students_collection = self._db.get_collection("2025-2026")
            query = {"estudiante_grado": grado, "estudiante_seccion": seccion}
            cedulas = students_collection.distinct("estudiante_cedula", query)
            logger.info(f"Found {len(cedulas)} students in section {grado}-{seccion}")
            return cedulas
        except Exception as e:
            logger.exception(
                f"Error fetching cedulas for section {grado}-{seccion}: {e}"
            )
            return []

    def get_section_average(self, grado: int | str, seccion: str) -> float:
        """
        Calculate the average of all students in a specific section.
        """
        cedulas = self._get_cedulas_for_section(grado, seccion)
        if not cedulas:
            return 0.0
        self.connect()
        try:
            collection = self._db.get_collection("calificaciones_inic_prim")
            cursor = collection.find({"estudiante_cedula": {"$in": cedulas}})
            section_averages = []
            count = 0
            for student_grades in cursor:
                count += 1
                avg = self.calculate_average(student_grades)
                if avg > 0:
                    section_averages.append(avg)
            if not section_averages:
                return 0.0
            return round(sum(section_averages) / len(section_averages), 2)
        except Exception as e:
            logger.exception(f"Error calculating section average: {e}")
            return 0.0

    def get_section_averages_by_area(
        self, grado: int | str, seccion: str
    ) -> dict[str, float]:
        """
        Calculate the average grade for each area across the entire section.
        Returns { "Matemática": 4.5, "Lenguaje": 3.8, ... }
        """
        cedulas = self._get_cedulas_for_section(grado, seccion)
        if not cedulas:
            return {}
        self.connect()
        try:
            collection = self._db.get_collection("calificaciones_inic_prim")
            cursor = collection.find({"estudiante_cedula": {"$in": cedulas}})
            area_totals = {}
            for student_grades in cursor:
                areas = student_grades.get("areas_de_formacion", {})
                for area_name, area_data in areas.items():
                    if not isinstance(area_data, dict):
                        continue
                    s_total = 0
                    s_count = 0
                    momento = area_data.get("primer_momento")
                    if isinstance(momento, dict):
                        actividades = momento.get("actividades", [])
                        if isinstance(actividades, list):
                            for act in actividades:
                                grade = act.get("calificacion", "").upper().strip()
                                if grade in self.GRADE_MAP:
                                    s_total += self.GRADE_MAP[grade]
                                    s_count += 1
                    if s_count > 0:
                        student_area_avg = s_total / s_count
                        if area_name not in area_totals:
                            area_totals[area_name] = [0.0, 0]
                        area_totals[area_name][0] += student_area_avg
                        area_totals[area_name][1] += 1
            result = {}
            for area, (total, count) in area_totals.items():
                result[area] = round(total / count, 2) if count > 0 else 0.0
            return result
        except Exception as e:
            logger.exception(f"Error calculating section averages by area: {e}")
            return {}