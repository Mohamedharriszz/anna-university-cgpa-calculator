from app.services.catalogue import catalogue_coverage_report
import json
from pathlib import Path

import pytest


DATA = Path(__file__).resolve().parents[1] / "app" / "data"

CATALOGUES = [
    "ai_ds_r2017_pending.json",
    "ai_ds_r2021_extracted.json",
    "ai_ds_r2025_2025_26.json",
    "ai_ds_r2025_rev1_2026_27.json",
]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("filename", CATALOGUES)
def test_catalogue_semester_credit_totals_reconcile_including_slots(filename):
    catalogue = load(filename)
    totals = {}
    for row in catalogue["courses"]:
        # Elective vertical/management options are intentionally unassigned to a
        # single semester; their eligible_semesters describe where they may be used.
        if row.get("semester") is None:
            assert row.get("eligible_semesters")
            assert all(1 <= int(value) <= 8 for value in row["eligible_semesters"])
            continue
        semester = int(row["semester"])
        credits = float(row["credits"])
        assert 1 <= semester <= 8
        assert credits >= 0
        totals[semester] = totals.get(semester, 0) + credits

    declared = catalogue["official_semester_credit_totals"]
    for semester, expected in declared.items():
        if semester.isdigit():
            assert totals[int(semester)] == expected

    # R2021 publishes VII/VIII totals as interchangeable internship placements.
    if "7_or_8" in declared:
        assert totals[7] == declared["7_or_8"]
        assert totals[8] == declared["8_or_7"]

    assert sum(totals.values()) == catalogue["total_programme_credits"]


@pytest.mark.parametrize("filename", CATALOGUES)
def test_catalogue_course_codes_are_unique_and_code_less_rows_are_explicit(filename):
    catalogue = load(filename)
    codes = [
        str(row["course_code"]).strip().upper()
        for row in catalogue["courses"]
        if row.get("course_code")
    ]
    assert len(codes) == len(set(codes))

    for row in catalogue["courses"]:
        if not row.get("course_code"):
            # These are curriculum slots/title-only records, not selectable transcript codes.
            assert row.get("kind") in {
                "elective_slot", "core_title_only", "mandatory_non_credit", "ncc_excluded", "co_curricular_non_credit", "internship", "project"
            }


@pytest.mark.parametrize("filename", CATALOGUES)
def test_catalogue_rows_have_source_provenance_and_explicit_gpa_metadata(filename):
    catalogue = load(filename)
    for row in catalogue["courses"]:
        assert row.get("source_url") or catalogue.get("source_url")
        assert row.get("source_section")
        assert isinstance(row.get("source_pdf_page"), int)
        assert isinstance(row.get("eligible_for_gpa"), bool) or row.get("kind") == "elective_slot"


def test_r2017_elective_groups_have_unique_codes_and_expected_slot_counts():
    catalogue = load("ai_ds_r2017_pending.json")
    groups = {group["slot"]: group for group in catalogue["elective_catalogues"]}
    assert set(groups) == {"PE-I", "PE-II", "PE-III", "PE-IV", "PE-V", "OE-I", "OE-II"}
    expected = {"PE-I": 5, "PE-II": 5, "PE-III": 5, "PE-IV": 5, "PE-V": 5, "OE-I": 24, "OE-II": 26}
    expected_pe_codes = {
        "PE-I": {"EC8691", "AD8001", "AD8002", "AD8003", "AD8004"},
        "PE-II": {"AD8005", "CW8591", "AD8006", "CS8603", "CS8072"},
        "PE-III": {"CS8081", "AD8007", "CS8791", "CS8085", "AD8008"},
        "PE-IV": {"AD8009", "AD8010", "AD8011", "AD8012", "AD8013"},
        "PE-V": {"AD8014", "AD8081", "MG8591", "AD8015", "AD8016"},
    }
    for slot, count in expected.items():
        options = groups[slot]["options"]
        assert len(options) == count
        codes = [item["course_code"].strip().upper() for item in options]
        assert len(codes) == len(set(codes))
        if slot in expected_pe_codes:
            assert set(codes) == expected_pe_codes[slot]
        assert all(item["credits"] for item in options)

    signals = next(item for item in groups["OE-II"]["options"] if item["course_code"] == "OEC753")
    assert signals["credits"] == "4"


def test_all_extracted_catalogues_remain_disabled():
    for filename in CATALOGUES:
        catalogue = load(filename)
        assert catalogue["enabled_for_calculation"] is False
        assert catalogue["source_verified"] is True
        assert catalogue["calculation_approval_status"].startswith("not_approved")



def test_r2025_revision_one_semester_one_makerspace_change_is_preserved():
    initial = load("ai_ds_r2025_2025_26.json")
    revised = load("ai_ds_r2025_rev1_2026_27.json")

    def semester_one(catalogue):
        return {
            row["course_code"]: (row["title"], row["credits"])
            for row in catalogue["courses"]
            if row.get("semester") == 1
        }

    initial_rows = semester_one(initial)
    revised_rows = semester_one(revised)

    assert initial_rows["ME25C04"] == ("Makerspace", "2")
    assert "ME25C16" not in initial_rows
    assert "EE25C11" not in initial_rows

    assert revised_rows["ME25C16"] == (
        "Makerspace: Group A - Mechanical Engineering", "1"
    )
    assert revised_rows["EE25C11"] == (
        "Makerspace: Group B - EEE & ECE", "1"
    )
    assert "ME25C04" not in revised_rows

    # Apart from the documented Semester I Makerspace split, the fixed
    # semester-summary rows in the two extracted catalogues must match.
    def normalized(catalogue):
        rows = [
            (
                row.get("semester"),
                row.get("course_code"),
                row.get("title"),
                row.get("credits"),
                row.get("category"),
                row.get("kind"),
            )
            for row in catalogue["courses"]
            if row.get("course_code") != "ME25C04"
            and row.get("course_code") not in {"ME25C16", "EE25C11"}
        ]
        return sorted(
            tuple("" if value is None else str(value) for value in row)
            for row in rows
        )

    assert normalized(initial) == normalized(revised)



def test_r2021_ai_ds_fixed_course_codes_and_credits_match_official_semester_tables():
    catalogue = load("ai_ds_r2021_extracted.json")
    expected = {
        1: {
            "IP3151": "0", "HS3152": "3", "MA3151": "4", "PH3151": "3",
            "CY3151": "3", "GE3151": "3", "GE3152": "1", "GE3171": "2",
            "BS3171": "2", "GE3172": "1",
        },
        2: {
            "HS3252": "2", "MA3251": "4", "PH3256": "3", "BE3251": "3",
            "GE3251": "4", "AD3251": "3", "GE3252": "1", "GE3271": "2",
            "AD3271": "2", "GE3272": "2",
        },
        3: {
            "MA3354": "4", "CS3351": "4", "AD3391": "3", "AD3351": "4",
            "AD3301": "4", "AL3391": "3", "AD3381": "1.5", "AD3311": "1.5",
            "GE3361": "1",
        },
        4: {
            "MA3391": "4", "AL3452": "4", "AL3451": "3", "AD3491": "3",
            "CS3591": "4", "GE3451": "2", "AD3411": "2", "AD3461": "2",
        },
        5: {
            "AD3501": "3", "CW3551": "3", "CS3551": "3", "CCS334": "3",
            "AD3511": "2", "AD3512": "2", "MX3084": "0",
        },
        6: {"CS3691": "4", "MX3089": "0"},
        7: {"GE3791": "2"},
        8: {"AD3811": "10"},
    }
    for semester, expected_rows in expected.items():
        actual_rows = {
            row["course_code"]: row["credits"]
            for row in catalogue["courses"]
            if row.get("semester") == semester and row.get("course_code")
        }
        assert actual_rows == expected_rows



@pytest.mark.parametrize(
    "filename",
    ["ai_ds_r2025_2025_26.json", "ai_ds_r2025_rev1_2026_27.json"],
)
def test_r2025_ai_ds_fixed_course_codes_and_credits_match_official_tables(filename):
    catalogue = load(filename)
    expected = {
        1: {
            "MA25C01": "4", "EN25C01": "2", "UC25H01": "1",
            "PH25C01": "3", "CY25C01": "3", "CS25C01": "3",
            "CS25C03": "3", "UC25A01": "1", "UC25A02": "1",
        },
        2: {
            "MA25C02": "4", "EE25C01": "3", "CS25C06": "4",
            "UC25H02": "1", "PH25C03": "3", "AD25201": "4",
            "EN25C02": "2", "ME25C05": "2", "UC25A03": "1",
            "UC25A04": "1",
        },
        3: {
            "MA25C14": "4", "CS25C08": "5", "CS25C09": "5",
            "AD25C01": "4", "CS25C11": "4", "EN25C03": "1",
        },
        4: {
            "MA25C13": "4", "CS25C12": "3", "AD25401": "3",
            "AD25402": "3", "AD25403": "1", "CS25C13": "5",
            "EN25C04": "1",
        },
    }
    if filename == "ai_ds_r2025_2025_26.json":
        expected[1]["ME25C04"] = "2"
    else:
        expected[1]["ME25C16"] = "1"
        expected[1]["EE25C11"] = "1"

    for semester, expected_rows in expected.items():
        actual_rows = {
            row["course_code"]: row["credits"]
            for row in catalogue["courses"]
            if row.get("semester") == semester and row.get("course_code")
        }
        assert actual_rows == expected_rows



def test_r2017_ai_ds_fixed_course_codes_and_credits_match_official_tables():
    catalogue = load("ai_ds_r2017_pending.json")
    expected = {
        1: {
            "HS8151": "4", "MA8151": "4", "PH8151": "3", "CY8151": "3",
            "GE8151": "3", "GE8152": "4", "GE8161": "2", "BS8161": "2",
        },
        2: {
            "HS8251": "4", "MA8252": "4", "AD8251": "3", "GE8291": "3",
            "BE8255": "3", "AD8252": "4", "GE8261": "2", "AD8261": "2",
        },
        3: {
            "MA8351": "4", "AD8301": "4", "AD8302": "3", "CS8392": "3",
            "AD8351": "4", "AD8311": "2", "CS8383": "2", "HS8381": "1",
        },
        4: {
            "MA8391": "4", "AD8401": "3", "AD8402": "3", "AD8403": "3",
            "AD8411": "2", "AD8412": "2", "AD8413": "2", "HS8461": "1",
        },
        5: {
            "AD8501": "4", "CW8691": "4", "AD8502": "4", "AD8551": "3",
            "AD8552": "3", "AD8511": "2", "AD8512": "2",
        },
        6: {
            "AD8601": "3", "AD8602": "3", "IT8501": "3", "IT8511": "2",
            "AD8611": "2", "HS8581": "1", "AD8612": "2",
        },
        7: {
            "AD8701": "3", "AD8702": "3", "AD8703": "3", "AD8704": "4",
            "AD8705": "4", "AD8711": "2", "AD8712": "2",
        },
        8: {"AD8811": "10"},
    }
    for semester, expected_rows in expected.items():
        actual_rows = {
            row["course_code"]: row["credits"]
            for row in catalogue["courses"]
            if row.get("semester") == semester and row.get("course_code")
        }
        assert actual_rows == expected_rows



def test_r2017_ai_ds_open_elective_codes_match_official_oe_pdf():
    catalogue = load("ai_ds_r2017_pending.json")
    groups = {group["slot"]: group for group in catalogue["elective_catalogues"]}
    expected = {
        "OE-I": {
            "OCE551", "OMD551", "OBT552", "OBM551", "OTL552", "OME551",
            "OBT553", "OCE552", "OPY551", "OMD552", "OCH551", "OBT551",
            "OME553", "OEI551", "OBM552", "OML552", "OBT554", "OMF551",
            "OAN551", "OTL551", "OTL553", "OMD553", "OTL554", "OIM551",
        },
        "OE-II": {
            "OAI751", "OEE751", "OBM751", "OGI751", "OPY751", "OEC751",
            "OML752", "OCH752", "OCE751", "OGI752", "OEN751", "OBM752",
            "OEE752", "OBT753", "OMF751", "OAN751", "OEC754", "OEC756",
            "OBT752", "OCH751", "OIE751", "OEC753", "OME752", "OME753",
            "OTL751", "OCY751",
        },
    }
    for slot, expected_codes in expected.items():
        actual_codes = {
            item["course_code"].strip().upper()
            for item in groups[slot]["options"]
        }
        assert actual_codes == expected_codes
        assert all(item["credits"] == "3" for item in groups[slot]["options"] if item["course_code"] != "OEC753")
    signals = next(item for item in groups["OE-II"]["options"] if item["course_code"] == "OEC753")
    assert signals["credits"] == "4"



def test_r2021_ai_ds_professional_and_management_electives_match_official_lists():
    catalogue = load("ai_ds_r2021_extracted.json")
    professional = {
        row["course_code"]
        for row in catalogue["courses"]
        if row.get("kind") == "professional_elective"
    }
    expected_professional = {
        "CCS350", "CCS360", "CCS364", "CCS369", "CCW331", "CCS349", "CCS338",
        "CCS335", "CCS332", "CCS336", "CCS370", "CCS366", "CCS374", "CCS342",
        "CCS358", "CCS372", "CCS341", "CCS367", "CCS365", "CCS368", "CCS362",
        "CCS344", "CCS343", "CCS363", "CCS351", "CB3591", "CCS339", "CCS354",
        "CCS333", "CCS352", "CCS371", "CCW332", "CCS353", "CCS347", "CCS373",
        "CCS361", "CCS355", "CCS340", "CCS359", "CCS331", "AD3001", "AD3002",
        "CCS357", "CCS348", "CCS337", "CCS345",
    }
    assert professional == expected_professional
    assert all(
        row["credits"] == "3"
        for row in catalogue["courses"]
        if row.get("kind") == "professional_elective"
    )

    management = {
        row["course_code"]
        for row in catalogue["courses"]
        if row.get("kind") == "management_elective"
    }
    assert management == {"GE3751", "GE3752", "GE3753", "GE3754", "GE3755", "GE3792"}



def test_curriculum_elective_slots_are_not_misclassified_as_excluded_courses():
    for filename in (
        "ai_ds_r2017_pending.json",
        "ai_ds_r2021_extracted.json",
        "ai_ds_r2025_2025_26.json",
        "ai_ds_r2025_rev1_2026_27.json",
    ):
        catalogue = load(filename)
        slots = [row for row in catalogue["courses"] if row.get("kind") == "elective_slot"]
        assert slots, filename
        assert all(row.get("eligible_for_gpa") is True for row in slots), filename
        assert all(row.get("eligibility_basis") == "curricular_registered_course_under_applicable_GPA_clause" for row in slots), filename



@pytest.mark.parametrize(
    "filename",
    ["ai_ds_r2025_2025_26.json", "ai_ds_r2025_rev1_2026_27.json"],
)
def test_r2025_code_less_curriculum_rows_match_published_titles_and_credits(filename):
    catalogue = load(filename)
    expected = {
        (1, "NCC / NSS / NSO / YRC"): "0",
        (2, "Foreign Language"): "1",
        (3, "Skill Development Course I"): "2",
        (4, "Skill Development Course II"): "2",
        (5, "Optimisation Techniques"): "2",
        (5, "Natural Language Processing"): "3",
        (5, "Programme Elective I"): "3",
        (5, "Programme Elective II"): "3",
        (5, "Machine Learning"): "4",
        (5, "Computer Networks"): "4",
        (5, "Internet of Things"): "3",
        (5, "Skill Development Course III"): "2",
        (5, "Industry Oriented Course I"): "1",
        (6, "Compiler Design"): "3",
        (6, "Programme Elective III"): "3",
        (6, "Open Elective"): "3",
        (6, "Deep Learning"): "4",
        (6, "Image Processing"): "3",
        (6, "UI/UX Design and Human Centered Design"): "3",
        (6, "Industry Oriented Course II"): "1",
        (6, "Full Stack Development Laboratory"): "2",
        (6, "Self-Learning Course"): "1",
        (7, "Programme Elective IV"): "3",
        (7, "Programme Elective V"): "3",
        (7, "Climate Change and Sustainability"): "2",
        (7, "Ethical Hacking and Penetration Testing"): "3",
        (7, "Engineering Entrepreneurship Development"): "3",
        (7, "Summer Internship"): "1",
        (8, "Project Work / Internship cum Project Work"): "8",
    }
    actual = {
        (row.get("semester"), row["title"]): row["credits"]
        for row in catalogue["courses"]
        if not row.get("course_code")
    }
    assert actual == expected
    assert all(
        row["eligible_for_gpa"] is True
        for row in catalogue["courses"]
        if not row.get("course_code") and row.get("kind") != "co_curricular_non_credit"
    )



def test_r2017_code_less_elective_slots_match_official_titles_and_credits():
    catalogue = load("ai_ds_r2017_pending.json")
    actual = {
        (row["semester"], row["title"], row["kind"], row["eligible_for_gpa"]): row["credits"]
        for row in catalogue["courses"]
        if not row.get("course_code")
    }
    expected = {
        (4, "Professional Elective I", "elective_slot", True): "3",
        (5, "Open Elective I", "elective_slot", True): "3",
        (6, "Professional Elective II", "elective_slot", True): "3",
        (6, "Professional Elective III", "elective_slot", True): "3",
        (7, "Open Elective II", "elective_slot", True): "3",
        (8, "Professional Elective IV", "elective_slot", True): "3",
        (8, "Professional Elective V", "elective_slot", True): "3",
    }
    assert actual == expected


def test_r2021_code_less_slots_and_noncredit_rows_match_official_tables():
    catalogue = load("ai_ds_r2021_extracted.json")
    actual = {
        (row["semester"], row["title"], row["kind"], row["eligible_for_gpa"]): row["credits"]
        for row in catalogue["courses"]
        if not row.get("course_code")
    }
    expected = {
        (2, "NCC Credit Course Level 1", "ncc_excluded", False): "0",
        (4, "NCC Credit Course Level 2", "ncc_excluded", False): "0",
        (5, "Professional Elective I", "elective_slot", True): "3",
        (5, "Professional Elective II", "elective_slot", True): "3",
        (5, "Mandatory Course I", "mandatory_non_credit", False): "0",
        (6, "Open Elective I", "elective_slot", True): "3",
        (6, "Professional Elective III", "elective_slot", True): "3",
        (6, "Professional Elective IV", "elective_slot", True): "3",
        (6, "Professional Elective V", "elective_slot", True): "3",
        (6, "Professional Elective VI", "elective_slot", True): "3",
        (6, "Mandatory Course II", "mandatory_non_credit", False): "0",
        (6, "NCC Credit Course Level 3", "ncc_excluded", False): "0",
        (7, "Elective - Management", "elective_slot", True): "3",
        (7, "Open Elective II", "elective_slot", True): "3",
        (7, "Open Elective III", "elective_slot", True): "3",
        (7, "Open Elective IV", "elective_slot", True): "3",
    }
    assert actual == expected
    source_credit_rows = {
        (row["semester"], row["title"]): row.get("source_credits")
        for row in catalogue["courses"]
        if row["title"].startswith("NCC Credit Course")
        or row["title"] in {"Mandatory Course I", "Mandatory Course II"}
    }
    assert source_credit_rows == {
        (2, "NCC Credit Course Level 1"): "2#",
        (4, "NCC Credit Course Level 2"): "3#",
        (5, "Mandatory Course I"): "Non-credit course",
        (6, "Mandatory Course II"): "Non-credit course",
        (6, "NCC Credit Course Level 3"): None,
    }



@pytest.mark.parametrize(
    "catalogue_id,expected_rows",
    [
        ("r2017", 61),
        ("r2021", 116),
        ("r2025_2025_26", 62),
        ("r2025_rev1_2026_27", 63),
    ],
)
def test_catalogue_coverage_report_is_transparent_and_never_approves_calculation(catalogue_id, expected_rows):
    report = catalogue_coverage_report(catalogue_id)
    coverage = report["coverage"]
    assert coverage["course_rows"] == expected_rows
    assert coverage["coded_rows"] + coverage["code_less_rows"] == expected_rows
    assert coverage["unique_fixed_course_codes"] <= coverage["coded_rows"]
    assert coverage["by_semester"]
    assert report["review_required"] is True
    assert report["calculation_enabled"] is False
    assert any("do not approve" in item for item in report["limitations"])


def test_catalogue_coverage_report_includes_elective_group_counts_for_r2017():
    report = catalogue_coverage_report("r2017")
    groups = {item["slot"]: item["option_count"] for item in report["coverage"]["elective_groups"]}
    assert groups == {"PE-I": 5, "PE-II": 5, "PE-III": 5, "PE-IV": 5, "PE-V": 5, "OE-I": 24, "OE-II": 26}


def test_catalogue_coverage_report_rejects_unknown_catalogue():
    with pytest.raises(KeyError):
        catalogue_coverage_report("unknown")



def test_r2021_mandatory_non_credit_courses_are_catalogued_but_excluded_from_gpa():
    catalogue = load("ai_ds_r2021_extracted.json")
    rows = {row["course_code"]: row for row in catalogue["courses"] if row.get("course_code")}
    assert rows["MX3084"]["title"] == "Disaster Risk Reduction and Management"
    assert rows["MX3084"]["semester"] == 5
    assert rows["MX3084"]["credits"] == "0"
    assert rows["MX3084"]["kind"] == "mandatory_non_credit"
    assert rows["MX3084"]["eligible_for_gpa"] is False
    assert rows["MX3089"]["title"] == "Industrial Safety"
    assert rows["MX3089"]["semester"] == 6
    assert rows["MX3089"]["credits"] == "0"
    assert rows["MX3089"]["kind"] == "mandatory_non_credit"
    assert rows["MX3089"]["eligible_for_gpa"] is False


@pytest.mark.parametrize(
    "filename",
    ["ai_ds_r2025_2025_26.json", "ai_ds_r2025_rev1_2026_27.json"],
)
def test_r2025_programme_elective_streams_match_official_title_only_options(filename):
    catalogue = load(filename)
    groups = catalogue.get("elective_catalogues", [])
    assert len(groups) == 6
    expected = {
        "Intelligent Computing": {
            "Reinforcement Learning", "Explainable AI", "Computational Neuroscience",
            "Generative AI", "MLOps",
        },
        "Data Analytics": {
            "Data Curation and Visualization", "Stream Data Analytics",
            "Social Network Analytics", "Bioinformatics", "Edge AI",
        },
        "Robotics": {
            "Robot Operating System", "Materials Informatics",
            "Robotics Vision and Sensing", "Expert Systems", "Multiagent Systems",
        },
        "Data Storage and Security": {
            "Big Data Frameworks", "Cloud Computing", "Cyber Security",
            "Cyber Forensics", "Quantum Cryptographic Techniques",
        },
        "Emerging Technology": {
            "Quantum Computing", "Vibe Coding", "GPU Programming",
            "Real Time Operating Systems", "Hardware Architectures for AI",
        },
        "Internet of Things and Smart Applications": {
            "Dynamic Paradigm for IoT", "Smart IoT Architecture",
            "Wearable Computing", "IoT in 5G Networks", "IoT and Smart Cities",
        },
    }
    assert {group["stream"] for group in groups} == set(expected)
    for group in groups:
        options = group["options"]
        assert len(options) == 5
        assert {option["title"] for option in options} == expected[group["stream"]]
        assert all(option.get("course_code") is None for option in options)
        assert all(option["credits"] == "3" for option in options)
        assert all(option["eligible_for_gpa"] is True for option in options)
        assert all(option["requires_transcript_code_match"] is True for option in options)
        assert group["source_pdf_page"] == 7


@pytest.mark.parametrize(
    "catalogue_id",
    ["r2025_2025_26", "r2025_rev1_2026_27"],
)
def test_r2025_coverage_report_counts_title_only_elective_streams(catalogue_id):
    report = catalogue_coverage_report(catalogue_id)
    groups = report["coverage"]["elective_groups"]
    assert len(groups) == 6
    assert {group["stream"] for group in groups} == {
        "Intelligent Computing",
        "Data Analytics",
        "Robotics",
        "Data Storage and Security",
        "Emerging Technology",
        "Internet of Things and Smart Applications",
    }
    assert all(group["option_count"] == 5 for group in groups)
    assert all(group["unique_course_codes"] == 0 for group in groups)


@pytest.mark.parametrize(
    "filename",
    ["ai_ds_r2025_2025_26.json", "ai_ds_r2025_rev1_2026_27.json"],
)
def test_r2025_semester_one_co_curricular_line_is_zero_credit_and_not_gpa_eligible(filename):
    catalogue = load(filename)
    row = next(item for item in catalogue["courses"] if item["title"] == "NCC / NSS / NSO / YRC")
    assert row["semester"] == 1
    assert row["course_code"] is None
    assert row["credits"] == "0"
    assert row["kind"] == "co_curricular_non_credit"
    assert row["eligible_for_gpa"] is False
    assert row["source_pdf_page"] == 3


def test_r2025_revision_one_makerspace_split_preserves_semester_one_credits():
    initial = load("ai_ds_r2025_2025_26.json")
    revised = load("ai_ds_r2025_rev1_2026_27.json")
    initial_makerspace = [r for r in initial["courses"] if r["title"] == "Makerspace"]
    revised_makerspace = [r for r in revised["courses"] if r["title"].startswith("Makerspace:")]
    assert len(initial_makerspace) == 1
    assert initial_makerspace[0]["credits"] == "2"
    assert len(revised_makerspace) == 2
    assert sum(int(r["credits"]) for r in revised_makerspace) == 2


@pytest.mark.parametrize(
    "filename",
    ["ai_ds_r2025_2025_26.json", "ai_ds_r2025_rev1_2026_27.json"],
)
def test_r2025_honours_minor_additional_course_slots_are_preserved_but_locked(filename):
    catalogue = load(filename)
    groups = catalogue.get("additional_course_catalogues", [])
    assert len(groups) == 6
    for semester in (5, 6, 7):
        assert {g["pathway"] for g in groups if g["semester"] == semester} == {"Honours", "Minor"}
    for group in groups:
        assert group["included_in_programme_total"] is False
        assert group["cgpa_inclusion"] == "conditional_on_successful_completion_under_R2025_Clauses_21_5_21_6"
        assert group["required_additional_credits"] == 18
        assert group["semester_pathway_credits"] == 6
        assert group["manual_review_required"] is True
        assert group["requires_transcript_code_match"] is True
        assert group["source_url"].startswith("https://cac.annauniv.edu/")
        assert group["source_section"] == "For Honours Degree / For Minor Degree"
        assert group["source_pdf_page"] in {5, 6, 7}
        assert all(course.get("course_code") is None for alternative in group["alternatives"] for course in alternative["courses"])
        for alternative in group["alternatives"]:
            assert sum(int(course["credits"]) for course in alternative["courses"]) == 6
    hons_v = next(g for g in groups if g["semester"] == 5 and g["pathway"] == "Honours")
    hons_vi = next(g for g in groups if g["semester"] == 6 and g["pathway"] == "Honours")
    assert hons_v["alternatives"][0]["courses"][0]["title"] == "Capstone Design Project - Level I"
    assert hons_vi["alternatives"][0]["courses"][0]["title"] == "Capstone Design Project - Level I"
    assert any("no course codes" in note for note in catalogue["additional_course_catalogue_notes"])
    assert any("Level II label" in note for note in catalogue["additional_course_catalogue_notes"])


@pytest.mark.parametrize(
    "catalogue_id",
    ["r2025_2025_26", "r2025_rev1_2026_27"],
)
def test_r2025_coverage_report_counts_conditional_additional_course_slots(catalogue_id):
    report = catalogue_coverage_report(catalogue_id)
    assert report["coverage"]["additional_course_groups"] == 6
    assert report["coverage"]["additional_course_option_rows"] == 15
    assert report["coverage"]["elective_groups_missing_source_provenance"] == 0
    assert report["coverage"]["additional_groups_missing_source_provenance"] == 0
