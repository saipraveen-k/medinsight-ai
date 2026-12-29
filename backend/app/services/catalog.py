"""Every test MedInsight understands: names labs use for it, a fallback adult range, and plain words."""

from dataclasses import dataclass

from app.models.medical import Category as C


@dataclass(frozen=True)
class Analyte:
    key: str
    name: str
    category: C
    aliases: tuple[str, ...]
    unit: str
    low: float | None
    high: float | None
    about: str
    if_high: str
    if_low: str
    low_matters: bool = True
    high_matters: bool = True
    # Values at which labs commonly phone the clinician. Only applied when units match `unit`.
    urgent_below: float | None = None
    urgent_above: float | None = None


_BENIGN_LOW = "A low value here is not usually a concern."

ANALYTES: tuple[Analyte, ...] = (
    # Blood count
    Analyte("hemoglobin", "Hemoglobin", C.BLOOD, ("hemoglobin", "haemoglobin", "hb", "hgb"), "g/dL", 12, 17,
            "The protein in red blood cells that carries oxygen.",
            "Can follow dehydration, smoking or living at altitude.",
            "Often called anemia. Common causes are low iron, low B12 or blood loss.", urgent_below=7),
    Analyte("rbc", "Red blood cells", C.BLOOD, ("rbc", "rbc count", "red blood cells", "red blood cell count", "total rbc count"),
            "10^6/uL", 4.0, 5.9, "The number of oxygen-carrying cells in your blood.",
            "Can follow dehydration, smoking or low oxygen levels.", "Can go along with anemia."),
    Analyte("wbc", "White blood cells", C.BLOOD,
            ("wbc", "wbc count", "white blood cells", "white blood cell count", "total wbc count", "total leucocyte count",
             "total leukocyte count", "tlc"), "10^3/uL", 4.0, 11.0, "The cells that fight infection.",
            "Often a sign the body is responding to infection, inflammation or stress.",
            "Can follow a viral infection or some medicines."),
    Analyte("platelets", "Platelets", C.BLOOD, ("platelets", "platelet count", "plt"), "10^3/uL", 150, 450,
            "Cell fragments that help blood clot.", "Can follow inflammation, infection or low iron.",
            "Can make bruising or bleeding easier.", urgent_below=20),
    Analyte("hematocrit", "Hematocrit", C.BLOOD, ("hematocrit", "haematocrit", "hct", "pcv", "packed cell volume"), "%", 36, 50,
            "The share of your blood made up of red cells.", "Often reflects dehydration.", "Can go along with anemia."),
    Analyte("mcv", "MCV", C.BLOOD, ("mcv", "mean corpuscular volume"), "fL", 80, 100, "The average size of your red blood cells.",
            "Larger cells can point to low B12 or folate.", "Smaller cells can point to low iron."),
    Analyte("mch", "MCH", C.BLOOD, ("mch", "mean corpuscular hemoglobin"), "pg", 27, 33,
            "The average amount of hemoglobin in each red cell.", "Can go along with low B12 or folate.",
            "Can go along with low iron."),
    Analyte("mchc", "MCHC", C.BLOOD, ("mchc",), "g/dL", 32, 36, "How concentrated hemoglobin is inside red cells.",
            "Uncommon; your clinician may repeat the test.", "Can go along with low iron."),
    Analyte("rdw", "RDW", C.BLOOD, ("rdw", "rdw cv"), "%", 11.5, 14.5, "How much your red cells vary in size.",
            "Can be an early hint of low iron, B12 or folate.", _BENIGN_LOW, low_matters=False),
    Analyte("mpv", "MPV", C.BLOOD, ("mpv", "mean platelet volume"), "fL", 7.5, 11.5, "The average size of your platelets.",
            "Usually read together with the platelet count.", "Usually read together with the platelet count.",
            low_matters=False, high_matters=False),
    Analyte("neutrophils", "Neutrophils", C.BLOOD, ("neutrophils", "neutrophil"), "%", 40, 80,
            "White cells that respond first to bacterial infection.", "Often rises with bacterial infection or stress.",
            "Can follow a viral infection or some medicines."),
    Analyte("lymphocytes", "Lymphocytes", C.BLOOD, ("lymphocytes", "lymphocyte"), "%", 20, 40,
            "White cells that respond to viruses and build immunity.", "Often rises with viral infection.",
            "Can dip during illness or stress."),
    Analyte("eosinophils", "Eosinophils", C.BLOOD, ("eosinophils", "eosinophil"), "%", 1, 6,
            "White cells linked to allergy.", "Often linked to allergy, asthma or parasites.", _BENIGN_LOW, low_matters=False),
    Analyte("monocytes", "Monocytes", C.BLOOD, ("monocytes", "monocyte"), "%", 2, 10, "White cells that clear up after infection.",
            "Can rise while recovering from infection.", _BENIGN_LOW, low_matters=False),
    Analyte("basophils", "Basophils", C.BLOOD, ("basophils", "basophil"), "%", 0, 2, "White cells involved in allergic reactions.",
            "Can be linked to allergy or inflammation.", _BENIGN_LOW, low_matters=False),
    # Sugar
    Analyte("fasting_glucose", "Fasting glucose", C.SUGAR,
            ("fasting glucose", "glucose fasting", "fasting blood glucose", "fasting blood sugar", "blood sugar fasting", "fbs"),
            "mg/dL", 70, 100, "Blood sugar after not eating overnight.",
            "Higher than expected after fasting. An HbA1c test shows the longer-term picture.",
            "Low blood sugar can cause shakiness, sweating or confusion.", urgent_below=50, urgent_above=450),
    Analyte("glucose", "Glucose", C.SUGAR, ("glucose", "blood glucose", "blood sugar", "glucose random", "random blood sugar"),
            "mg/dL", 70, 140, "The sugar in your blood at the time of the test.",
            "Depends on when you last ate. A fasting or HbA1c test gives a clearer answer.",
            "Low blood sugar can cause shakiness, sweating or confusion.", urgent_below=50, urgent_above=450),
    Analyte("hba1c", "HbA1c", C.SUGAR, ("hba1c", "hb a1c", "glycated hemoglobin", "glycosylated hemoglobin", "a1c"), "%", 4.0, 5.6,
            "Your average blood sugar over about three months.",
            "Above the usual range. Results from 5.7% are often described as prediabetes and from 6.5% as diabetes.",
            _BENIGN_LOW, low_matters=False),
    # Lipids
    Analyte("total_cholesterol", "Total cholesterol", C.LIPIDS, ("total cholesterol", "cholesterol", "cholesterol total"), "mg/dL",
            None, 200, "All the cholesterol in your blood added together.",
            "Best read alongside LDL and HDL, which matter more on their own.", _BENIGN_LOW, low_matters=False),
    Analyte("ldl", "LDL cholesterol", C.LIPIDS, ("ldl", "ldl cholesterol", "direct ldl", "ldl direct", "cholesterol ldl"), "mg/dL",
            None, 100, "Often called \u201cbad\u201d cholesterol because it can build up in arteries.",
            "Higher levels raise the chance of heart disease over time. The right target depends on your overall risk.",
            _BENIGN_LOW, low_matters=False),
    Analyte("hdl", "HDL cholesterol", C.LIPIDS, ("hdl", "hdl cholesterol", "cholesterol hdl"), "mg/dL", 40, None,
            "Often called \u201cgood\u201d cholesterol because it helps clear the other kinds.", "Higher HDL is generally fine.",
            "Lower HDL is linked to higher heart risk. Activity and not smoking can help raise it.", high_matters=False),
    Analyte("triglycerides", "Triglycerides", C.LIPIDS, ("triglycerides", "triglyceride", "tg"), "mg/dL", None, 150,
            "A type of fat your body uses for energy.",
            "Can rise after eating, with alcohol, or with high blood sugar.", _BENIGN_LOW, low_matters=False),
    Analyte("vldl", "VLDL cholesterol", C.LIPIDS, ("vldl", "vldl cholesterol"), "mg/dL", 5, 40,
            "Carries triglycerides around the body.", "Usually moves together with triglycerides.", _BENIGN_LOW, low_matters=False),
    # Kidney
    Analyte("creatinine", "Creatinine", C.KIDNEY, ("creatinine", "serum creatinine"), "mg/dL", 0.6, 1.3,
            "A waste product your kidneys filter out.",
            "Can mean the kidneys are filtering more slowly. Dehydration and high muscle mass also raise it.",
            "Often reflects lower muscle mass.", low_matters=False),
    Analyte("bun", "Blood urea nitrogen", C.KIDNEY, ("bun", "blood urea nitrogen"), "mg/dL", 7, 20,
            "A waste product from protein that the kidneys clear.", "Often rises with dehydration or slower kidney filtering.",
            "Can reflect a low-protein diet.", low_matters=False),
    Analyte("urea", "Urea", C.KIDNEY, ("urea", "blood urea", "serum urea"), "mg/dL", 15, 43,
            "A waste product from protein that the kidneys clear.", "Often rises with dehydration or slower kidney filtering.",
            "Can reflect a low-protein diet.", low_matters=False),
    Analyte("uric_acid", "Uric acid", C.KIDNEY, ("uric acid", "serum uric acid"), "mg/dL", 3.5, 7.2,
            "A waste product from breaking down certain foods.", "Can lead to gout or kidney stones in some people.",
            _BENIGN_LOW, low_matters=False),
    Analyte("egfr", "eGFR", C.KIDNEY, ("egfr", "estimated gfr"), "mL/min/1.73m2", 60, None,
            "An estimate of how well your kidneys filter blood.", "Higher is generally fine.",
            "Suggests slower filtering. One low result is usually repeated before drawing conclusions.", high_matters=False),
    # Liver
    Analyte("alt", "ALT", C.LIVER, ("alt", "sgpt", "alanine aminotransferase", "alanine transaminase"), "U/L", 0, 50,
            "An enzyme that leaks from liver cells when they are irritated.",
            "Common causes are fatty liver, alcohol, some medicines and viral infection.", _BENIGN_LOW, low_matters=False),
    Analyte("ast", "AST", C.LIVER, ("ast", "sgot", "aspartate aminotransferase", "aspartate transaminase"), "U/L", 0, 40,
            "An enzyme found in the liver and in muscle.", "Can come from the liver or from recent hard exercise.",
            _BENIGN_LOW, low_matters=False),
    Analyte("alp", "Alkaline phosphatase", C.LIVER, ("alkaline phosphatase", "alp"), "U/L", 30, 147,
            "An enzyme from the liver and bones.", "Can come from bile flow or from bone growth and healing.",
            "Uncommon; can be linked to nutrition.", low_matters=False),
    Analyte("ggt", "GGT", C.LIVER, ("ggt", "ggtp", "gamma gt", "gamma glutamyl transferase"), "U/L", 0, 73,
            "A liver enzyme sensitive to alcohol and some medicines.", "Often rises with alcohol, medicines or bile flow problems.",
            _BENIGN_LOW, low_matters=False),
    Analyte("bilirubin", "Total bilirubin", C.LIVER, ("total bilirubin", "bilirubin total", "bilirubin"), "mg/dL", 0.2, 1.3,
            "A yellow pigment made when red cells break down.",
            "Can cause yellowing of the skin or eyes. A harmless inherited trait is one common cause.",
            _BENIGN_LOW, low_matters=False),
    Analyte("albumin", "Albumin", C.LIVER, ("albumin", "serum albumin"), "g/dL", 3.4, 5.4,
            "The main protein in blood, made by the liver.", "Usually reflects dehydration.",
            "Can reflect nutrition, inflammation, or liver or kidney problems."),
    Analyte("total_protein", "Total protein", C.LIVER, ("total protein", "protein total"), "g/dL", 6.0, 8.3,
            "All the protein in your blood added together.", "Can follow dehydration or long-running inflammation.",
            "Can reflect nutrition, or liver or kidney problems."),
    # Electrolytes
    Analyte("sodium", "Sodium", C.ELECTROLYTES, ("sodium", "serum sodium", "na"), "mmol/L", 135, 145,
            "A mineral that balances fluid in your body.", "Most often means not enough water.",
            "Can follow some medicines, vomiting or drinking a lot of water.", urgent_below=120, urgent_above=160),
    Analyte("potassium", "Potassium", C.ELECTROLYTES, ("potassium", "serum potassium", "k"), "mmol/L", 3.5, 5.1,
            "A mineral that keeps your heartbeat steady.",
            "Can come from kidney problems or medicines, or from how the sample was handled.",
            "Can follow vomiting, diarrhea or water tablets.", urgent_below=2.5, urgent_above=6.5),
    Analyte("chloride", "Chloride", C.ELECTROLYTES, ("chloride", "serum chloride", "cl"), "mmol/L", 98, 107,
            "A mineral that works with sodium to balance fluid.", "Usually read together with sodium.",
            "Usually read together with sodium."),
    Analyte("calcium", "Calcium", C.ELECTROLYTES, ("calcium", "serum calcium", "total calcium", "calcium total"), "mg/dL", 8.5, 10.5,
            "A mineral for bones, nerves and muscles.", "Often repeated first. Can involve the parathyroid glands.",
            "Can go along with low vitamin D or low albumin.", urgent_below=6, urgent_above=13),
    # Thyroid
    Analyte("tsh", "TSH", C.THYROID, ("tsh", "tsh thyroid stimulating hormone", "thyroid stimulating hormone"), "uIU/mL", 0.4, 4.5,
            "The signal that tells your thyroid how hard to work.", "Can mean the thyroid is underactive.",
            "Can mean the thyroid is overactive, or that thyroid medicine needs adjusting."),
    Analyte("t3", "Total T3", C.THYROID, ("t3", "t3 triiodothyronine", "total t3"), "ng/mL", 0.58, 1.59, "One of the thyroid hormones.",
            "Read together with TSH.", "Read together with TSH."),
    Analyte("t4", "Total T4", C.THYROID, ("t4", "t4 thyroxine", "total t4"), "ug/dL", 4.87, 11.72, "The main thyroid hormone.",
            "Read together with TSH.", "Read together with TSH."),
    # Vitamins and iron
    Analyte("vitamin_d", "Vitamin D", C.VITAMINS, ("vitamin d", "25 vitamin d", "25 oh vitamin d", "25 hydroxy vitamin d"), "ng/mL",
            30, 100, "Helps your body use calcium and keep bones strong.", "Usually from high-dose supplements.",
            "Very common. Sunlight, food and supplements can raise it."),
    Analyte("vitamin_b12", "Vitamin B12", C.VITAMINS, ("vitamin b12", "b12", "vit b12"), "pg/mL", 200, 900,
            "Needed for nerves and for making red blood cells.", "Usually from supplements.",
            "Can cause tiredness or tingling. More common with vegetarian diets and some medicines.", high_matters=False),
    Analyte("iron", "Iron", C.VITAMINS, ("iron", "serum iron"), "ug/dL", 49, 181, "The mineral used to make hemoglobin.",
            "Can follow supplements. Usually read together with ferritin.", "Can lead to anemia over time."),
    Analyte("ferritin", "Ferritin", C.VITAMINS, ("ferritin", "serum ferritin"), "ng/mL", 20, 300,
            "Shows how much iron your body has stored.",
            "Can rise with inflammation as well as with extra iron.", "The clearest sign of low iron stores."),
    # Inflammation
    Analyte("esr", "ESR", C.INFLAMMATION, ("esr", "erythrocyte sedimentation rate"), "mm/hr", 0, 20, "A general sign of inflammation.",
            "Shows inflammation somewhere, but not where or why.", _BENIGN_LOW, low_matters=False),
    Analyte("crp", "C-reactive protein", C.INFLAMMATION, ("crp", "c reactive protein", "hs crp", "hscrp", "cardio c reactive protein"),
            "mg/L", 0, 5, "A general sign of inflammation.", "Often rises with infection or injury.", _BENIGN_LOW, low_matters=False),
    Analyte("homocysteine", "Homocysteine", C.INFLAMMATION, ("homocysteine",), "umol/L", 5, 15,
            "An amino acid linked to B vitamins and heart health.", "Often goes along with low B12 or folate.", _BENIGN_LOW,
            low_matters=False),
)

BY_KEY = {a.key: a for a in ANALYTES}
BY_ALIAS = {alias: a for a in ANALYTES for alias in a.aliases}
