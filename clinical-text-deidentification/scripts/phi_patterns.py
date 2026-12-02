# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the clinical-text-deidentification skill for Biorouter.
"""
The identifier patterns and the date finder of the phi-deidentification skill
(scripts/safe_harbor.py, phi-deidentification 1.0.1), copied unchanged so that
this skill reads dates, record numbers, Social Security numbers, telephone
numbers, ZIP codes, ages over 89 and the other identifier shapes exactly as that
skill does. Each copied block sits between a BEGIN COPY and an END COPY line.
tests/test_clinical_text_deidentification.py compares both blocks with safe_harbor.py when
the two skills sit side by side in one repository. Do not edit the blocks here:
change safe_harbor.py, then copy them again.

The only text outside the blocks is this note and the two imports the blocks
need. Nothing here prints, reads files or uses the network.
"""

from __future__ import annotations

import re
import unicodedata


# BEGIN COPY phi-deidentification/scripts/safe_harbor.py: category words
# Category words: a value made only of these is a coded vocabulary, not a name.
CATEGORY_WORDS = frozenset("""
male female man woman men women boy girl other others intersex nonbinary non-binary transgender
trans cisgender yes no y n true false t f present absent positive negative pos neg detected
undetected reactive nonreactive non-reactive normal abnormal high low medium mid moderate mild
severe critical none any some all ok done pending complete completed incomplete partial final
preliminary active inactive resolved chronic acute alive dead deceased living expired died
death survived never former current ever past daily weekly monthly occasional occasionally
quit smoker nonsmoker non-smoker smoking drinker nondrinker heavy light white black asian
african american indian alaska alaskan native hawaiian pacific islander hispanic latino
latina latinx non-hispanic caucasian multiracial multiple race mixed middle eastern arab
south east north west southeast southwest northeast northwest central single married
divorced widowed separated partnered domestic partner left right bilateral both midline
unilateral placebo control controls case cases treatment treated untreated intervention
exposed unexposed baseline screening follow-up followup randomized randomised enrolled
withdrawn ongoing terminated inpatient outpatient emergency ambulatory observation elective
urgent routine hospice rehab rehabilitation home nursing facility skilled health care
discharged transferred admitted english spanish chinese mandarin cantonese vietnamese
tagalog korean russian arabic french german portuguese japanese hindi italian polish
monday tuesday wednesday thursday friday saturday sunday january february march april may
june july august september october november december spring summer autumn fall winter
mother father parent parents spouse sibling child son daughter brother sister grandparent
grandmother grandfather guardian friend self relative husband wife aunt uncle cousin
not or and of to the a an in on with without unknown declined refused missing applicable
available reported stated prefer say decline answer family household multi nuclear extended
physician physicians doctor nurse nurses practitioner practitioners assistant assistants
resident residents fellow fellows attending intern interns student students technician
technologist pharmacist therapist midwife dentist surgeon clinician provider staff specialist
consultant hospitalist md np pa rn lpn cna do registered licensed certified vocational
medicine surgery surgical medical internal general primary secondary tertiary specialty
practice department dept clinic unit service ward center centre hospital office telehealth
telemedicine virtual visit phone telephone email mail letter text video portal
breast lung lungs colon rectum rectal colorectal prostate pancreas pancreatic liver hepatic
kidney kidneys renal bladder brain spine spinal skin bone bones marrow blood heart cardiac
stomach gastric esophagus esophageal ovary ovarian uterus uterine cervix cervical thyroid
neck chest abdomen abdominal pelvis pelvic lymph node nodes muscle joint knee hip shoulder
ankle elbow eye ear nose throat mouth tongue soft tissue upper lower anterior posterior
lateral medial proximal distal small large cell cells icu nicu picu micu sicu cvicu ccu pacu
neuro labor delivery stepdown step-down telemetry floor wing virus
alone children siblings sons daughters brothers sisters grandchildren grandchild roommate roommates
friends girlfriend boyfriend fiance fiancee niece nephew stepmother stepfather stepparent independently
assisted adult adults infant infants baby babies teen teens elderly
catholic protestant christian muslim islam jewish judaism hindu hinduism buddhist buddhism
sikh atheist agnostic mormon lds baptist methodist lutheran orthodox evangelical presbyterian
episcopalian pentecostal adventist quaker unitarian spiritual nonreligious religious
""".split()) | frozenset("""
first second third fourth fifth sixth seventh eighth ninth tenth next last initial subsequent
one two three four five six seven eight nine ten more less double triple races patient patients
pt new up follow end study early late termination unscheduled scheduled week weeks month months
day days year years hour hours cycle course wave round period session time pre post op peri
intra interim washout extension open label blind standard usual dose doses dosage arm arms
cohort group groups team teams alpha beta gamma delta phase stage grade class level risk long
term short life common law gender fluid queer genderqueer agender questioning sign language
haitian creole farsi persian urdu punjabi bengali gujarati tamil telugu thai lao khmer hmong
somali amharic tigrinya swahili yoruba igbo hausa ukrainian armenian greek hebrew turkish
dutch swedish norwegian danish finnish hungarian czech romanian serbian croatian bosnian
albanian burmese nepali indonesian malay samoan tongan marshallese chamorro ilocano cebuano
navajo asl medicare medicaid medi-cal commercial private public government federal state
self-pay selfpay uninsured insured underinsured hmo ppo epo pos tricare champva va veterans
workers compensation charity managed advantage supplemental dual eligible ineligible
nonprofit military employed unemployed self-employed retired disabled homemaker student
teacher engineer farmer laborer driver manager clerk lawyer accountant artist writer
programmer scientist researcher chef cook cashier mechanic electrician plumber carpenter
firefighter police soldier veteran salesperson sales retail construction service
healthcare education agriculture manufacturing urban rural suburban metropolitan frontier
remote midwest mountain coastal inland mobile landline work cell office mailing billing
temporary permanent valid invalid expired suspended revoked locked failed success
successful verified unverified enrolled terminated approved denied birth marriage
failure disease diseases disorder disorders syndrome fracture fractures injury injuries
infection infections deficiency insufficiency embolism stroke attack shock arrest fibrillation
flutter hypertension hypotension diabetes mellitus insipidus obesity overweight underweight
depression depressive anxiety dementia delirium seizure seizures epilepsy migraine headache
pain fever cough nausea vomiting diarrhea diarrhoea constipation bleeding hemorrhage haemorrhage
anemia anaemia sepsis septic pneumonia influenza flu covid sars asthma bronchitis emphysema
fibrosis cirrhosis hepatitis ulcer ulcers reflux hernia obstruction perforation stenosis
thrombosis aneurysm dissection ischemia ischaemia infarction infarct angina palpitations edema
oedema effusion nodule nodules mass masses lesion lesions cyst cysts polyp polyps tumor tumors
tumour tumours cancer cancers carcinoma sarcoma lymphoma leukemia leukaemia melanoma myeloma
metastasis metastases metastatic benign malignant malignancy neoplasm neoplasia adenoma squamous
ductal lobular invasive situ pulmonary coronary atrial ventricular arterial artery arteries
venous vein veins vascular cerebral cerebrovascular cardiovascular respiratory gastrointestinal
gi intestinal bowel urinary tract genital reproductive endocrine metabolic immune nervous
system systemic lupus arthritis gout sclerosis palsy apnea apnoea sleep insomnia cold throat
pink sickle cystic iron vitamin morbid peptic celiac coeliac lyme strep staph hay major minor
bipolar schizophrenia autism adhd ptsd ocd substance abuse dependence overdose withdrawal
poisoning burn burns wound wounds laceration contusion concussion sprain strain dislocation
amputation transplant rejection dialysis esrd ckd aki chf cad mi cva tia dvt pe afib hiv aids
hcv hbv tb tuberculosis essential idiopathic congenital hereditary familial genetic autoimmune
allergic viral bacterial fungal toxic traumatic alcoholic diabetic hypertensive ischemic
hemorrhagic obstructive restrictive interstitial inflammatory degenerative cognitive mental
behavioral behavioural psychiatric impairment decline loss hearing vision visual blindness
deafness disability delay developmental learning intellectual eating personality mood panic
phobia misuse opioid alcohol tobacco nicotine cannabis cocaine recurrent relapsed refractory
remission relapse progression progressive stable unstable controlled uncontrolled response
responder nonresponder equivocal indeterminate inconclusive borderline elevated decreased
increased reduced preserved ejection fraction systolic diastolic herpes zoster simplex
bifida phenomenon dysfunction degeneration macular tunnel carpal tremor exacerbation rule out
stemi nstemi hemoglobin haemoglobin hematocrit platelet platelets count counts wbc rbc cbc bmp
cmp sodium potassium chloride bicarbonate calcium magnesium phosphate phosphorus glucose
creatinine urea nitrogen bun albumin protein proteins bilirubin alkaline phosphatase alt ast
ggt ldh troponin lactate ferritin cholesterol triglycerides triglyceride hdl ldl vldl a1c hba1c
tsh insulin cortisol panel ratio culture cultures screen titer titre antibody antibodies
antigen pcr igg igm iga ige crp esr inr ptt bnp procalcitonin urinalysis urine serum plasma
stool sputum csf saliva swab biopsy aspirate fluid function lipid lipids basic comprehensive
differential smear gram stain sensitivity susceptibility fasting random total free direct
indirect x-ray xray radiograph ct mri pet ultrasound echo ecg ekg eeg emg scan imaging
resection repair replacement bypass graft stent intubation ventilation transfusion infusion
injection implant implantation removal drainage debridement excision incision reduction
fixation fusion cesarean caesarean section vaginal induction epidural anesthesia anaesthesia
sedation regional local block nerve physical occupational speech therapy therapies
rehabilitation progress note notes discharge summary consent report reports form forms order
orders referral admission h&p arm leg legs hand hands foot feet finger fingers toe toes forearm
thigh calf buttock back face facial head scalp nail heel antecubital deltoid gluteal flank
groin axilla axillary inguinal lobe lobes quadrant segment ventricle atrium aorta aortic valve
mitral tricuspid pulmonic temporal frontal parietal occipital cortex cerebellum brainstem
hippocampus thalamus amygdala striatum pituitary adrenal gland glands duodenum jejunum ileum
cecum appendix sigmoid ascending descending transverse anus anal trachea bronchus bronchial
larynx pharynx sinus sinuses mandible maxilla jaw teeth tooth oral dental gum gums lip lips
cheek nipple areola testis testicle scrotum penis vulva vagina endometrium fallopian tube tubes
placenta umbilical spleen splenic biliary bile duct ducts thymus peritoneum peritoneal pleura
pleural pericardium pericardial mediastinum diaphragm rib ribs sternum clavicle scapula humerus
radius ulna femur tibia fibula patella sacrum coccyx vertebra vertebrae disc retina retinal
cornea lens optic orbit hair fundus macula nasal tonsil tonsils parathyroid salivary parotid
lymphatic vessel vessels capillary superficial deep apex base root body tail dome wall line
lines intravenous subcutaneous intramuscular topical inhaled inhalation sublingual
transdermal enteral parenteral po sq sc im intrathecal ophthalmic buccal tablet tablets
capsule capsules solution suspension cream ointment patch spray drops syrup powder gel lotion
inhaler suppository mg ml mcg units extended release er xr sr ir aspirin warfarin morphine
fentanyl acetaminophen paracetamol naproxen tramadol codeine methadone buprenorphine naloxone
saline sulfate oxide hydrochloride citrate acetate carbonate gluconate succinate tartrate
maleate besylate mesylate fumarate bromide ferrous oil lactated ringers bid tid qid prn qd qhs
qam qpm stat proliferative nonproliferative mild-moderate team staff unit units care
inner outer curative palliative adjuvant neoadjuvant maintenance salvage confirmed suspected
probable possible presumed rash hives anaphylaxis itching swelling laparoscopic robotic
endoscopic percutaneous closed person in-person audio procedure procedures test tests exam
examination lab labs blue shield permanente unitedhealthcare anthem molina centene wellcare
ambetter highmark carefirst premera regence wellmark passport license licence mrn ssn itin
national visa card type types status statuses method methods mode modes category categories
class classes level levels code codes value values flag flags score scores result results
given held missed omitted administered documented instructions medication medications list
social ion channel channels transcription translation factor factors receptor receptors ligand
enzyme enzymes kinase kinases transporter hormone cytokine chemokine growth signaling
signalling domain binding membrane nuclear mitochondrial ribosomal coding noncoding rna dna
mrna mirna lncrna gene genes oncogene suppressor wild mutant variant variants deletion
insertion duplication amplification missense nonsense frameshift splice synonymous
pathogenic uncertain significance likely exon intron allele homozygous heterozygous
hemizygous germline somatic copy gain luminal basal enriched claudin checking savings
""".split()) | frozenset("""
escherichia klebsiella clostridioides candida aspergillus salmonella shigella listeria neisseria
haemophilus legionella proteus serratia morganella providencia bacteroides moraxella bordetella
treponema borrelia chlamydia chlamydophila mycoplasma ureaplasma pneumocystis toxoplasma giardia
vibrio yersinia brucella francisella bartonella rickettsia coxiella nocardia actinomyces gardnerella
prevotella veillonella kingella eikenella aggregatibacter coli aureus difficile pylori pneumoniae
aeruginosa epidermidis faecalis faecium influenzae albicans glabrata auris cloacae mirabilis
marcescens baumannii maltophilia fragilis perfringens gonorrhoeae trachomatis pallidum burgdorferi
jejuni enterica typhi typhimurium cholerae monocytogenes agalactiae pyogenes mutans viridans
lugdunensis saprophyticus oxytoca freundii aerogenes vulgaris catarrhalis meningitidis pertussis
parainfluenzae neoformans fumigatus jirovecii falciparum vivax gondii lamblia histolytica vaginalis
hominis genitalium pneumophila avium kansasii abscessus leprae
""".split())
# Category words that are also common given names or surnames ("June", "White", "Ward",
# "Wing", "Long"). They do not stop a value from reading as a person's name.
NAME_LIKE_CATEGORY_WORDS = frozenset("""
may june april august white black ward wing case low long major summer autumn winter fall
north south east west northeast northwest southeast southwest central mass cole head
""".split())
# Multi-word state and country names, which Safe Harbor allows: not names or places of the
# kind a category check looks for.
STATE_COUNTRY_NAMES = frozenset(s.strip() for s in """
new hampshire|new jersey|new mexico|new york|north carolina|north dakota|rhode island|
south carolina|south dakota|west virginia|district of columbia|puerto rico|american samoa|
northern mariana islands|virgin islands|us virgin islands|united states|united states of america|
united kingdom|great britain|south africa|south korea|north korea|new zealand|saudi arabia|
sri lanka|costa rica|el salvador|dominican republic|czech republic|ivory coast|sierra leone|
burkina faso|papua new guinea|trinidad and tobago|bosnia and herzegovina|united arab emirates|
hong kong|cape verde|central african republic|equatorial guinea|east timor|timor-leste|
solomon islands|marshall islands|san marino|vatican city|south sudan|north macedonia|
antigua and barbuda|saint lucia|saint kitts and nevis|guinea-bissau|mainland china|
british columbia|new brunswick|nova scotia|prince edward island|northwest territories|
""".replace("\n", "").split("|") if s.strip())
# Word endings of medical vocabulary (specialties, diseases, procedures, drug stems), with
# the shortest word each one counts in. No given name or surname in common use ends this
# way at that length: "Ingram" is too short for -gram, Lithuanian surnames in -aitis are
# not -itis.
CLINICAL_ENDINGS = (
    ("ology", 7), ("ologic", 8), ("ological", 9), ("iatry", 7), ("iatric", 8), ("iatrics", 9),
    ("itis", 6), ("osis", 7), ("emia", 6), ("aemia", 7), ("oma", 7), ("omas", 8), ("ectomy", 8),
    ("otomy", 7), ("ostomy", 8), ("plasty", 8), ("scopy", 8), ("graphy", 8), ("gram", 8),
    ("pathy", 7), ("algia", 7), ("plegia", 8), ("penia", 8), ("trophy", 7), ("uria", 7),
    ("ism", 6), ("mab", 7), ("tinib", 7), ("pril", 7), ("olol", 7), ("statin", 8),
    ("sartan", 8), ("cillin", 8), ("mycin", 8), ("oxacin", 9), ("azole", 8), ("tidine", 9),
    ("dipine", 9), ("formin", 8), ("gliptin", 9), ("glitazone", 11), ("gliflozin", 11),
    ("glutide", 9), ("parin", 7), ("platin", 9), ("taxel", 9), ("rubicin", 10), ("ovir", 8),
    ("avir", 8), ("ivir", 8), ("ercept", 9), ("dronate", 9), ("semide", 9), ("thiazide", 10),
    ("oxetine", 9), ("azepam", 9), ("triptan", 10), ("lukast", 10), ("olone", 9), ("isone", 9),
    ("profen", 9), ("fenac", 9), ("coxib", 9), ("caine", 9), ("codone", 9), ("phylline", 10),
    ("terol", 9), ("tropium", 10), ("cycline", 10), ("penem", 9), ("bactam", 10), ("xaban", 8),
    ("gatran", 10), ("parib", 9), ("ciclib", 10), ("lisib", 9), ("tecan", 10), ("poside", 9),
    ("fosfamide", 12), ("phosphamide", 14), ("trexate", 11), ("abine", 9), ("sertib", 10),
    ("zole", 8), ("xifen", 9), ("coccus", 9), ("cocci", 8), ("bacter", 10), ("monas", 10),
    ("bacillus", 10),
    # Adjectives and nouns of anatomy, disease and chemistry: fibrillation, ventricular,
    # ischemic, diabetic, psychotic, pancreatic, dialysis, psoriasis, metastasis, obstructive,
    # progressive, fracture, lipase, calcium, steroid, sputum, cholesterol, chloride, sulfate.
    ("ation", 8), ("ular", 7), ("emic", 7), ("etic", 7), ("otic", 7), ("atic", 7), ("ysis", 7),
    ("iasis", 8), ("tasis", 8), ("ctive", 8), ("ssive", 8), ("ture", 7), ("ase", 6), ("ium", 7),
    ("oid", 6), ("tum", 6), ("llum", 8), ("erol", 8), ("adol", 8), ("diol", 8), ("anol", 7),
    ("oride", 7), ("ptide", 7), ("phate", 7), ("lfate", 7), ("trate", 7), ("etate", 7),
    ("onate", 9),
)
NOT_CLINICAL = frozenset({"euphemia", "bohemia"})


def _clinical_word(w: str) -> bool:
    if w in NOT_CLINICAL or (w.endswith("itis") and w[-5:-4] in ("a", "y")):
        return False
    return any(len(w) >= n and w.endswith(end) for end, n in CLINICAL_ENDINGS)


# "site" says what category its values are only after a word that makes it a body site.
CATEGORY_HEADER_PHRASES = ("primary site", "tumor site", "tumour site", "body site", "anatomic site",
                           "anatomical site", "biopsy site", "injection site", "infection site",
                           "surgical site", "metastatic site", "metastasis site", "lesion site",
                           "cancer site", "disease site", "cell line", "cell lines", "cell type")
# A column whose values repeat like a category: at most this many distinct values, or
# every distinct value seen at least this many times on average.
CATEGORY_MAX_DISTINCT = 20
CATEGORY_MIN_REPEATS = 3
NAME_PARTICLES = frozenset({"van", "von", "de", "der", "den", "da", "di", "del", "della", "dos",
                            "du", "la", "le", "bin", "ibn", "al", "el", "y", "e", "st", "ter",
                            "ten", "ap"})


def _is_category_value(v: str) -> bool:
    words = re.findall(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", v.lower())
    return bool(words) and not re.search(r"\d", v) and all(
        w in CATEGORY_WORDS or _clinical_word(w) for w in words)


# Scripts written without capital letters (Chinese, Japanese, Korean, Arabic, Hebrew, the
# Indic scripts, Thai, Georgian, ...) give a name no shape that tells it from a category
# word, so a short value in one is read as a possible name or place, unless it is one of
# these common category words (sex, yes and no, positive and negative, unknown, ...).
CASELESS_CATEGORY_VALUES = frozenset("""
男 女 男性 女性 是 否 有 无 無 未知 不详 不詳 不明 阳性 阴性 陽性 陰性 正常 异常 異常 左 右 双侧 雙側 両側
高 中 低 轻 輕 重 轻度 輕度 中度 重度 已婚 未婚 离异 離異 丧偶 喪偶 门诊 門診 住院 急诊 急診 外来 入院 存活
死亡 生存 甲 乙 丙 丁 はい いいえ あり なし
남 여 남성 여성 남자 여자 예 아니오 아니요 네 있음 없음 양성 음성 정상 비정상 미상 모름 외래 입원 생존 사망
ذكر أنثى انثى نعم لا مجهول ايجابي إيجابي سلبي طبيعي
זכר נקבה כן לא חיובי שלילי תקין
पुरुष महिला स्त्री हाँ हां नहीं अज्ञात सकारात्मक नकारात्मक सामान्य
ชาย หญิง ใช่ ไม่ใช่ ไม่ ไม่ทราบ บวก ลบ ปกติ ผิดปกติ
مرد زن بله خیر عورت ہاں نہیں
""".split()) | frozenset({"غير معروف", "לא ידוע"})
# END COPY phi-deidentification/scripts/safe_harbor.py: category words


# BEGIN COPY phi-deidentification/scripts/safe_harbor.py: patterns and dates
# ================================================================ patterns
# Each entry: (identifier type, compiled regex, replacement). A replacement is
# a string, or a function of the match that returns the new text or None to
# leave the match alone (a validator said it is not an identifier).

MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?"
         r"|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
MONTH_NOT_MAY = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|june?|july?"
                 r"|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
YEAR4 = r"(?:1[89]\d{2}|20\d{2})"
DAY = r"(?:0?[1-9]|[12]\d|3[01])"
MON_NUM = r"(?:0?[1-9]|1[0-2])"
TIME = r"(?:(?:T|\s+)\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:\s?[AaPp]\.?[Mm]\.?)?(?:Z|[+-]\d{2}:?\d{2})?)?"
US_STATES = (r"(?:AL|AK|AZ|AR|CA|CO|CT|DE|DC|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS"
             r"|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|PR|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY)")
STREET_SUFFIX = (r"(?:street|st|avenue|ave|boulevard|blvd|road|rd|drive|dr|lane|ln|court|ct|way"
                 r"|place|pl|terrace|ter|circle|cir|parkway|pkwy|highway|hwy|square|sq|trail|trl"
                 r"|alley|aly|crescent|cres|close|row|walk|loop|plaza|plz)")
ID_LABELS = (
    r"(?:mrn|mr\s*(?:#|no\.?|number)|medical\s+record(?:\s+(?:number|no\.?|#))?|record\s+(?:number|no\.?|#)"
    r"|chart\s+(?:number|no\.?|#)|patient\s+(?:id|number|no\.?)|account(?:\s+(?:number|no\.?|#))?"
    r"|acct\.?(?:\s+(?:number|no\.?|#))?|member\s+(?:id|number|no\.?|#)"
    r"|policy(?:\s+(?:id|number|no\.?|#))?|subscriber(?:\s+(?:id|number|no\.?))?"
    r"|group\s+(?:number|no\.?|#)|beneficiary(?:\s+(?:id|number|no\.?))?"
    r"|health\s+plan(?:\s+(?:id|number|no\.?))?|medicaid(?:\s+(?:id|number|no\.?))?"
    r"|medicare(?:\s+(?:id|number|no\.?))?|insurance(?:\s+(?:id|number|no\.?|#))?"
    r"|driver'?s?\s+licen[cs]e(?:\s+(?:number|no\.?|#))?|licen[cs]e\s+plate"
    r"|licen[cs]e(?:\s+(?:number|no\.?|#))?|certificate(?:\s+(?:number|no\.?|#))?"
    r"|cert\.?(?:\s+(?:number|no\.?|#))?|dea(?:\s+(?:number|no\.?|#))?|npi"
    r"|serial(?:\s+(?:number|no\.?|#))?|s/n|sn(?![a-z])|s\.n\.|device\s+(?:id|serial|number)|udi|imei|vin"
    r"|plate(?:\s+(?:number|no\.?|#))?|passport(?:\s+(?:number|no\.?|#))?"
    r"|case\s+(?:id|number|no\.?)|accession(?:\s+(?:number|no\.?|#))?"
    r"|specimen\s+(?:id|number|no\.?)|identifier|id)"
)
# Domain endings a host-and-path address is recognised by when it has no scheme or www.
URL_TLDS = (r"(?:com|org|net|edu|gov|mil|info|biz|io|me|ly|co|us|uk|ca|au|gl|gd|tv|app|dev|ai"
            r"|xyz|health)")
NAME_LABELS = (r"(?:patient|pt|name|full\s+name|contact|spouse|wife|husband|partner|mother"
               r"|father|parent|son|daughter|sibling|brother|sister|guardian|caregiver"
               r"|emergency\s+contact|next\s+of\s+kin|nok|employer)")
# Month names in French, German, Spanish, Italian, Portuguese and Dutch. They are read as
# a date only with a four-digit year after them, so "Marco" or "mars" alone stay.
FOREIGN_MONTH = (r"(?:janvier|janv|f[ée]vrier|f[ée]vr|mars|avril|avr|mai|juin|juillet|juil|ao[uû]t"
                 r"|septembre|octobre|novembre|d[ée]cembre|d[ée]c|januar|j[äa]nner|jaenner|j[äa]n"
                 r"|februar|m[äa]rz|maerz|m[äa]r|juni|juli|oktober|okt|dezember|dez|enero|febrero"
                 r"|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre"
                 r"|diciembre|dic|gennaio|febbraio|aprile|maggio|giugno|luglio|settembre|ottobre"
                 r"|dicembre|janeiro|fevereiro|mar[çc]o|maio|junho|julho|setembro|outubro|dezembro"
                 r"|januari|februari|maart|mei|augustus)")
# Words after which a day and a month with no year are a date ("seen 14/3", "on 03-14").
DATE_CONTEXT = (r"(?:seen|on|dated|since|until|till|admitted|discharged|visited|visit|appt"
                r"|appointment|returned|presented|scheduled|reviewed)")
# A count after the numbers makes them a range, not a date ("seen 10-12 times").
NOT_A_DATE_AFTER = (r"(?!\s*(?:times|x\b|days?\b|weeks?\b|wks?\b|months?\b|mos?\b|years?\b|yrs?\b"
                    r"|hours?\b|hrs?\b|mins?\b|minutes|mg\b|mcg\b|ml\b|units?\b|%|percent|patients"
                    r"|visits|occasions|episodes|doses|tabs?\b|per\b))")
SOCIAL_NETWORKS = (r"(?:facebook|fb|instagram|ig|twitter|tiktok|snapchat|linkedin|youtube|reddit"
                   r"|telegram|whatsapp|wechat|skype|discord|mastodon|bluesky|tumblr|pinterest"
                   r"|github|myspace)")
# A letter of a script without capital letters, as a regex class: Hebrew, Arabic, the Indic
# scripts, Thai, Lao, Georgian, Hangul, kana and CJK ideographs (see _caseless_letter).
CASELESS_CLASS = ("[\u0590-\u05ff\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\u0900-\u0dff\u0e00-\u0eff"
                  "\u10d0-\u10ff\u1100-\u11ff\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af"
                  "\uf900-\ufaff\ufb1d-\ufdff\ufe70-\ufeff]")
# Words written after "Instagram:" that are not a handle.
NOT_A_HANDLE = (r"(?:yes|no|none|n/?a|nil|unknown|declined|refused|private|deleted|inactive|active"
                r"|not|null|only|user|account|profile|preferred|available|unavailable|ok|okay|group"
                r"|groups|message|messages|messaging|call|calls|video|chat|used|uses|requested|pending"
                r"|blocked|verified|unverified|linked|unlinked|consented|opted)\b")


def _year_of(m: re.Match) -> str:
    text = m.group(0)
    y = re.search(r"(?<!\d)(1[89]\d{2}|20\d{2})", text)
    return y.group(1) if y else "[DATE]"


def _year_and_month(m: re.Match):
    """The year of "2021-03". A month that is the next year's last two digits ("2010-11",
    "2011/12") is a season or a school year as often as a month, and is left alone; a
    column of months is still found as a whole, because its other months are read."""
    month = m.group("m")
    if len(month) == 2 and int(month) == (int(m.group("y")) + 1) % 100:
        return None
    return m.group("y")


def cap_old_year(year: str, reference_year: int) -> str:
    """[90_OR_OLDER] for a four-digit year at least 90 years before the reference year: as the
    year of a birth date it reveals an age over 89, so no date column keeps it."""
    if re.fullmatch(r"\d{4}", year) and reference_year - int(year) >= 90:
        return "[90_OR_OLDER]"
    return year


def _capped_year(repl, reference_year: int):
    def capped(m: re.Match):
        out = repl(m)
        return cap_old_year(out, reference_year) if isinstance(out, str) else out
    return capped


def _keep_label(placeholder: str):
    """Replace only the named group `v`, keeping the label before it."""
    def repl(m: re.Match) -> str:
        return m.group(0)[: m.start("v") - m.start()] + placeholder + m.group(0)[m.end("v") - m.start():]
    return repl


def _digits(s: str) -> str:
    return re.sub(r"\D", "", s)


def _phone_intl(m: re.Match):
    return "[PHONE]" if 8 <= len(_digits(m.group(0))) <= 15 else None


def _iban(m: re.Match):
    s = re.sub(r"\s", "", m.group(0)).upper()
    if not 15 <= len(s) <= 34:
        return None
    rearranged = s[4:] + s[:4]
    try:
        num = "".join(str(int(c, 36)) for c in rearranged)
    except ValueError:
        return None
    return "[ACCOUNT]" if int(num) % 97 == 1 else None


def _ipv6(m: re.Match):
    return "[IP]" if re.search(r"[0-9A-Fa-f]", m.group(0)) and m.group(0).count(":") >= 2 else None


def _code(m: re.Match):
    s = m.group(0)
    if len(s) < 6 or len(re.findall(r"\d", s)) < 4 or not re.search(r"[A-Za-z]", s):
        return None
    if re.fullmatch(r"rs[1-9]\d{0,9}|ENS(?:[A-Z]{3})?[EFGPRT]\d{11}(?:\.\d{1,3})?", s):
        return None  # dbSNP and Ensembl identifiers name genes and variants, not people (exact shapes)
    return "[ID]"


def _long_number(m: re.Match):
    # The digits of a dbSNP or Ensembl identifier (rs..., ENSG...) name a variant or a gene: an rsID in
    # lower case of up to ten digits, an Ensembl identifier of exactly eleven (round 5).
    before = m.string[max(0, m.start() - 12):m.start()]
    digits = m.group(0)
    if re.search(r"(?:^|[^A-Za-z0-9])rs$", before) and len(digits) <= 10 and not digits.startswith("0"):
        return None
    if re.search(r"(?:^|[^A-Za-z0-9])ENS(?:[A-Z]{3})?[EFGPRT]$", before) and len(digits) == 11:
        return None
    return "[ID]"


def _city_state(m: re.Match) -> str:
    return "[CITY], " + m.group("st")


def _state_zip(m: re.Match) -> str:
    return m.group("st") + " [ZIP]"


def _labelled_name(m: re.Match):
    """A name after "Patient", "Contact" or "Mother", unless it is a category word
    ("Patient Refused", "Contact Phone")."""
    if _is_category_value(m.group("v")):
        return None
    return _keep_label("[NAME]")(m)


def _caseless_labelled_name(m: re.Match):
    """A name in a script without capital letters after a title or a label, unless it is a
    common category word ("Patient: 男")."""
    if m.group("v").strip() in CASELESS_CATEGORY_VALUES:
        return None
    return _keep_label("[NAME]")(m)


def _age90(m: re.Match) -> str:
    return "90+ years"


def _age_label(m: re.Match) -> str:
    return m.group("label") + " 90+"


# Ages of 90 and over written out in words ("ninety-two", "one hundred and one").
AGE_WORD = (r"(?:ninety(?:[\s-]+(?:one|two|three|four|five|six|seven|eight|nine))?"
            r"|(?:one|a)[\s-]+hundred(?:[\s-]+(?:and[\s-]+)?(?:one|two|three|four|five|six"
            r"|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen))?)")
AGE_WORD_RX = re.compile(r"(?i)\b(?:ninety|(?:one|a)[\s-]+hundred)\b")
AGE_NUM = r"(?:9\d|1[0-4]\d)"


def _coordinate_pair(m: re.Match):
    a, b = (float(x) for x in re.findall(r"[+-]?\d+(?:\.\d+)?", m.group(0))[:2])
    return "[GEO]" if abs(a) <= 90 and abs(b) <= 180 and max(abs(a), abs(b)) >= 10 else None


def birth_year_pattern(reference_year: int) -> tuple[str, re.Pattern, object]:
    """A year written after "born", "DOB" or "year of birth": kept unless the person
    would be 90 or older in the reference year."""
    def repl(m: re.Match):
        if reference_year - int(m.group("v")) >= 90:
            return _keep_label("[90_OR_OLDER]")(m)
        return None
    rx = re.compile(r"(?i)\b(?:born(?:\s+in)?|b\.|birth\s*year|year\s+of\s+birth|yob|d\.?o\.?b\.?"
                    r"|date\s+of\s+birth|birth\s*date)\s*[:=]?\s*(?P<v>" + YEAR4 + r")(?!\d)")
    return ("birth_year", rx, repl)


# Order matters: earlier patterns take their span before later ones look.
PATTERNS: list[tuple[str, re.Pattern, object]] = [
    ("photo", re.compile(r"(?i)data:image/[a-z0-9.+-]+;base64,[A-Za-z0-9+/=\s]+"), "[PHOTO]"),
    ("url", re.compile(r"(?i)\b(?:https?|s?ftp|file)://[^\s<>\"']+|\bwww\.[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/[^\s<>\"']*)?"), "[URL]"),
    # A host and a path with no scheme ("fb.me/jane.doe", "clinic-x.org/p/7"), and a bare
    # domain on the commonest endings ("example.com").
    ("url", re.compile(r"(?i)(?<![\w@./-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+" + URL_TLDS
                       + r"(?::\d+)?/[^\s<>\"']*"), "[URL]"),
    ("url", re.compile(r"(?i)(?<![\w@./-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:com|org|net|edu|gov|io|info|biz)"
                       r"(?![\w-])(?!\.[a-z0-9])"), "[URL]"),
    # An apostrophe may sit inside the local part ("j.o'brien@...").
    ("email", re.compile(r"(?i)(?<![\w.%+-])[a-z0-9._%+-]+(?:'[a-z0-9._%+-]+)*@[a-z0-9.-]+\.[a-z]{2,}(?![\w-])"), "[EMAIL]"),
    # A login written as user@host, with no domain ending.
    ("email", re.compile(r"(?i)(?<![\w.%+@-])[a-z][a-z0-9._%+-]*@[a-z][a-z0-9-]*(?![\w@-])(?!\.[a-z0-9])"), "[EMAIL]"),
    # Social media handles: "@jane_doe", and a handle after the name of a network.
    ("social", re.compile(r"(?<![\w@.+/-])@[A-Za-z_][A-Za-z0-9_.]{0,29}[A-Za-z0-9_](?![\w@])"), "[HANDLE]"),
    ("social", re.compile(r"(?i)\b(?P<label>" + SOCIAL_NETWORKS + r")\b\s*(?:handle|account|profile|user(?:name)?)?\s*[:=]?\s*"
                          r"(?P<v>[/@][A-Za-z0-9_.-]{1,}|(?=[A-Za-z0-9_.-]*[A-Za-z])(?=[A-Za-z0-9_.-]*[._\d])"
                          r"[A-Za-z0-9_][A-Za-z0-9_.-]{2,})"), _keep_label("[HANDLE]")),
    # A handle of letters only after "Instagram:" or "skype:", a name in capitals after
    # "Facebook:", and a handle with a digit, dot or underscore after "on Instagram as".
    ("social", re.compile(r"(?i)\b(?P<label>" + SOCIAL_NETWORKS + r"\b\s*(?:handle|account|profile|user(?:name)?|id)?"
                          r"\s*[:=]\s*)(?!" + NOT_A_HANDLE + r")(?P<v>(?-i:[A-Z][a-zA-Z'-]+(?:\s+[A-Z][a-zA-Z'-]+){0,2})"
                          r"|[A-Za-z][A-Za-z0-9_.-]{1,29})(?![\w@])"), _keep_label("[HANDLE]")),
    ("social", re.compile(r"(?i)\b(?P<label>" + SOCIAL_NETWORKS + r"\b\s*(?:handle|account|profile|user(?:name)?)?"
                          r"\s+as\s+)(?P<v>(?=[A-Za-z0-9_.-]*[A-Za-z])(?=[A-Za-z0-9_.-]*[._\d])"
                          r"[A-Za-z0-9_][A-Za-z0-9_.-]{2,})(?![\w@])"), _keep_label("[HANDLE]")),
    # A Reddit user ("u/jdoe"), but not a unit ("10 u/day", "u/kg").
    ("social", re.compile(r"(?<![\w/])(?<!\d\s)u/(?!(?:kg|day|days|d|hr|hrs|h|hour|hours|ml|l|dl|min|mins|wk"
                          r"|week|dose|g|mg|mcg|unit|units)\b)[A-Za-z0-9_-]{3,20}(?![\w/])"), "[HANDLE]"),
    ("device", re.compile(r"(?i)(?<![0-9a-f:-])[0-9a-f]{2}([:-])[0-9a-f]{2}(?:\1[0-9a-f]{2}){4}(?![0-9a-f:-])"), "[DEVICE_ID]"),
    ("device", re.compile(r"(?i)(?<![0-9a-f.])[0-9a-f]{4}\.[0-9a-f]{4}\.[0-9a-f]{4}(?![0-9a-f.])"), "[DEVICE_ID]"),
    ("ip", re.compile(r"(?i)(?<![0-9a-f:])(?:[0-9a-f]{1,4}:){7}[0-9a-f]{1,4}(?![0-9a-f:])"), _ipv6),
    ("ip", re.compile(r"(?i)(?<![0-9a-f:])(?:[0-9a-f]{1,4}(?::[0-9a-f]{1,4}){0,6})?::(?:[0-9a-f]{1,4}(?::[0-9a-f]{1,4}){0,6})?(?:\.\d{1,3}){0,3}(?![0-9a-f:])"), _ipv6),
    ("ip", re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?![\d.])"), "[IP]"),
    # Coordinates: labelled, in degrees with a compass letter, or a precise "lat, lon" pair.
    ("geo", re.compile(r"(?i)\b(?P<label>lat(?:itude)?|lon(?:gitude)?|lng|gps|geocode|coord(?:inate)?s?)\s*[:=]?\s*(?P<v>[+-]?\d{1,3}\.\d+(?:\s*[,/;]\s*[+-]?\d{1,3}\.\d+)?)"), _keep_label("[GEO]")),
    ("geo", re.compile(r"(?<![\w.])[+-]?\d{1,3}(?:\.\d+)?\s*\u00b0\s*(?:\d{1,2}(?:\.\d+)?\s*['\u2032]\s*(?:\d{1,2}(?:\.\d+)?\s*[\"\u2033]\s*)?)?[NSEWnsew](?![A-Za-z])"), "[GEO]"),
    ("geo", re.compile(r"(?<![\d.])[+-]?\d{1,2}\.\d{3,}\s*,\s*[+-]?\d{1,3}\.\d{3,}(?![\d.])"), _coordinate_pair),
    ("id", re.compile(r"(?i)\b(?P<label>" + ID_LABELS + r")\s*(?:[:#=]\s*)?(?P<v>(?=[A-Z0-9/.-]*\d)[A-Z0-9][A-Z0-9/.-]{2,}[A-Z0-9])"), _keep_label("[ID]")),
    # A number written after "#" ("Hospital #A-998").
    ("id", re.compile(r"(?i)(?<![\w&#])#\s?(?P<v>(?=[A-Z0-9-]*\d)[A-Z0-9][A-Z0-9-]{2,}[A-Z0-9])(?![\w-])"), _keep_label("[ID]")),
    # A user name and a four-digit tag ("jdoe#1234"), after the labelled numbers ("MRN#1234").
    ("social", re.compile(r"(?<![\w#@.])[A-Za-z][A-Za-z0-9_.]{1,31}#\d{4}(?![\w#])"), "[HANDLE]"),
    ("ssn", re.compile(r"(?i)\b(?:ssn|social\s+security(?:\s+(?:number|no\.?|#))?)\s*[:#]?\s*(?P<v>\d{3}[\s-]?\d{2}[\s-]?\d{4})(?!\d)"), _keep_label("[SSN]")),
    ("ssn", re.compile(r"(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])"), "[SSN]"),
    # Spaced: a space before it is fine ("ss# 123 45 6789"), a digit and a space is not.
    ("ssn", re.compile(r"(?<!\d)(?<!\d )\d{3} \d{2} \d{4}(?!\d)(?! \d)"), "[SSN]"),
    ("health_plan", re.compile(r"(?i)(?<![A-Z0-9])[1-9][AC-HJKMNP-RT-Y][AC-HJKMNP-RT-Y0-9]\d-?[AC-HJKMNP-RT-Y][AC-HJKMNP-RT-Y0-9]\d-?[AC-HJKMNP-RT-Y]{2}\d{2}(?![A-Z0-9])"), "[HEALTH_PLAN_ID]"),
    ("account", re.compile(r"(?i)(?<![A-Z0-9])[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,7}(?:\s?[A-Z0-9]{1,3})?(?![A-Z0-9])"), _iban),
    # Card-style numbers written in groups (contiguous ones fall to the long-number rule).
    ("account", re.compile(r"(?<![\d-])\d{4}([ -])\d{4}\1\d{4}\1\d{1,7}(?![\d-])"), "[ACCOUNT]"),
    ("account", re.compile(r"(?<![\d-])\d{4}([ -])\d{6}\1\d{4,5}(?![\d-])"), "[ACCOUNT]"),
    ("device", re.compile(r"\(01\)\d{14}(?:\(\d{2,4}\)[A-Za-z0-9-]+)*"), "[DEVICE_ID]"),
    ("vehicle", re.compile(r"(?i)(?<![A-Z0-9])(?=[A-Z0-9]*\d)(?=[A-Z0-9]*[A-HJ-NPR-Z])[A-HJ-NPR-Z0-9]{17}(?![A-Z0-9])"), "[VEHICLE_ID]"),
    # Dates with a four-digit year keep the year only.
    ("date", re.compile(r"(?<![\d.])" + YEAR4 + r"[-/.]" + MON_NUM + r"[-/.]" + DAY + TIME + r"(?![\d])"), _year_of),
    ("date", re.compile(r"(?<![\d.])" + DAY + r"([-/.])" + DAY + r"\1" + YEAR4 + TIME + r"(?!\d)"), _year_of),
    ("date", re.compile(r"(?i)(?<![\w])" + DAY + r"(?:st|nd|rd|th)?[-\s/.]?(?:of\s+)?" + MONTH + r"\.?[-\s/.,]*" + YEAR4 + TIME + r"(?!\d)"), _year_of),
    ("date", re.compile(r"(?i)(?<![\w])" + MONTH + r"\.?[-\s]+" + DAY + r"(?:st|nd|rd|th)?,?[-\s]+" + YEAR4 + TIME + r"(?!\d)"), _year_of),
    ("date", re.compile(r"(?i)(?<!\d)" + YEAR4 + r"[-\s/.]" + MONTH + r"\.?[-\s/.]" + DAY + r"(?!\d)"), _year_of),
    ("date", re.compile(r"(?i)(?<![\w])" + MONTH + r"\.?[-\s/,]+" + YEAR4 + r"(?!\d)"), _year_of),
    ("date", re.compile(r"(?<![\d/.-])" + MON_NUM + r"[/-]" + YEAR4 + r"(?![\d/-])"), _year_of),
    ("date", re.compile(r"(?<![\d.])" + YEAR4 + r"(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])(?:T?\d{4,6})?(?![\d.])"), _year_of),
    # Month names of other languages, with a four-digit year ("14 mars 2021", "14. März 2021",
    # "15 de marzo de 2020", "März 2021").
    ("date", re.compile(r"(?i)(?<![\w])" + DAY + r"\.?\s*(?:de\s+)?" + FOREIGN_MONTH + r"\.?,?\s*(?:de\s+)?"
                        + YEAR4 + r"(?!\d)"), _year_of),
    ("date", re.compile(r"(?i)(?<![\w])" + FOREIGN_MONTH + r"\.?,?\s+(?:de\s+)?" + YEAR4 + r"(?!\d)"), _year_of),
    # A year and a month with no day ("2021-03", "2021/03", "2021-3", "2021 Mar", "2021-Mar"),
    # as a monthly export writes them. A year range ("2019-2021", "FY2019-20") is not one,
    # and "2021 may" in a sentence is a verb.
    ("date", re.compile(r"(?<![\w./-])(?P<y>" + YEAR4 + r")[-/](?P<m>" + MON_NUM + r")(?!\d)(?![-/.]\d)"),
     _year_and_month),
    ("date", re.compile(r"(?<![\w./-])" + YEAR4 + r"(?:(?:[-/.]\s*|\s+)(?:(?i:" + MONTH_NOT_MAY + r")|May)"
                        r"|[-/.]\s*(?i:may))\b\.?"), _year_of),
    # Dates without a four-digit year cannot be reduced to one.
    ("date", re.compile(r"(?<![\d/.-])" + DAY + r"([-/.])" + DAY + r"\1\d{2}(?![\d/.-])"), "[DATE]"),
    ("date", re.compile(r"(?i)(?<![\w])" + DAY + r"[-/]" + MONTH + r"[-/]\d{2}(?!\d)"), "[DATE]"),
    ("date", re.compile(r"(?i)(?<![\w])" + DAY + r"(?:st|nd|rd|th)?\s+(?:of\s+)?" + MONTH_NOT_MAY + r"\b\.?"), "[DATE]"),
    ("date", re.compile(r"(?i)(?<![\w])" + MONTH_NOT_MAY + r"\.?\s+" + DAY + r"(?:st|nd|rd|th)?\b"), "[DATE]"),
    # Month/day without a year; "1/2" (a fraction) is left alone.
    ("date", re.compile(r"(?<![\d/.-])(?:(?:0[1-9]|1[0-2])/(?:0[1-9]|[12]\d|3[01])|(?:0?[1-9]|1[0-2])/(?:1[3-9]|2\d|3[01]))(?![\d/.-])"), "[DATE]"),
    # Day and month in the other orders, after a word that says a date follows: "seen
    # 14/3" (a day over 12 first), "on 03-14" or "on 14-03", "seen 14.3." (German).
    # Round 8: also with a hyphen or a dash and no leading zero when one number is over 12 ("seen 14-3").
    ("date", re.compile(r"(?i)\b(?P<label>" + DATE_CONTEXT + r")\s+(?P<v>(?:(?:1[3-9]|2\d|3[01])/(?:0?[1-9]|1[0-2])"
                        r"|(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])|(?:1[3-9]|2\d|3[01])[-\u2013](?:0?[1-9]|1[0-2])"
                        r"|(?:0?[1-9]|1[0-2])[-\u2013](?:1[3-9]|2\d|3[01]))(?![\d/.\u2013-])"
                        r"|(?:0?[1-9]|[12]\d|3[01])\.(?:0?[1-9]|1[0-2])\.(?!\d))" + NOT_A_DATE_AFTER),
     _keep_label("[DATE]")),
    # Telephone and fax numbers.
    ("phone", re.compile(r"(?i)\b(?:tel(?:ephone)?|phone|ph|fax|facsimile|cell|mobile|pager)\.?(?:\s*(?:no\.?|number|#))?\s*[:#]?\s*(?P<v>\+?[\d(][\d\s().-]{5,}\d)"), _keep_label("[PHONE]")),
    ("phone", re.compile(r"(?<![\w+])(?:\+1[\s.-]?|1[\s.-])?\(?[2-9]\d{2}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?![\w])"), "[PHONE]"),
    ("phone", re.compile(r"(?<![\w])\+\d{1,3}(?:[\s.-]?\(?\d{1,4}\)?){2,5}(?![\w])"), _phone_intl),
    # Geography smaller than a state.
    ("zip", re.compile(r"(?i)\b(?:zip(?:\s*code)?|postal\s*code|post\s*code)\s*[:#]?\s*(?P<v>\d{5}(?:-\d{4})?)(?!\d)"), _keep_label("[ZIP]")),
    ("zip", re.compile(r"\b(?P<st>" + US_STATES + r")\s+\d{5}(?:-\d{4})?(?![\d-])"), _state_zip),
    ("zip", re.compile(r"(?<![\d-])\d{5}-\d{4}(?![\d-])"), "[ZIP]"),
    ("address", re.compile(r"(?<![\w])\d{1,6}[A-Za-z]?\s+(?:[NSEW]\.?\s+)?(?:[A-Z0-9][A-Za-z0-9'.-]*\s+){1,4}(?i:" + STREET_SUFFIX + r")\.?(?![\w])(?:,?\s*(?i:apt|apartment|suite|ste|unit|fl|floor|#)\.?\s*#?\s*[A-Za-z0-9-]+)?"), "[ADDRESS]"),
    ("address", re.compile(r"(?i)\bp\.?\s*o\.?\s*box\s+\d+"), "[ADDRESS]"),
    ("address", re.compile(r"(?i)\b(?:address|addr|residence|resides|home\s+address)\s*[:=]\s*(?P<v>[^;|\n]{4,120})"), _keep_label("[ADDRESS]")),
    ("address", re.compile(r"\b[A-Z][a-zA-Z.'-]+(?:\s+[A-Z][a-zA-Z.'-]+){0,2},\s*(?P<st>" + US_STATES + r")\b(?=\s+\[ZIP\]|\s*$|\s*[,;.])"), _city_state),
    # Names that text marks as names.
    ("name", re.compile(r"\b(?:Mr|Mrs|Ms|Mx|Miss|Dr|Prof)\.?\s+[A-Z][a-zA-Z'-]+(?:\s+[A-Z][a-zA-Z'-]+){0,2}"), "[NAME]"),
    # The name may not be another label ("Patient Name: X" replaces X, not "Name").
    ("name", re.compile(r"(?i:\b" + NAME_LABELS + r")\s*[:=]?\s*(?!(?i:" + NAME_LABELS + r")\b)"
                        r"(?P<v>[A-Z][a-zA-Z'-]+(?:[\s,]+[A-Z][a-zA-Z'-]+){0,3})"), _labelled_name),
    # The same in a script without capital letters ("Dr. 박지훈", "Patient: 林子涵").
    ("name", re.compile(r"(?:\b(?:Mr|Mrs|Ms|Mx|Miss|Dr|Prof)\.?\s*|(?i:\b" + NAME_LABELS + r")\s*[:=]?\s*)"
                        r"(?P<v>" + CASELESS_CLASS + r"+(?:[\s\u30fb\u00b7]" + CASELESS_CLASS + r"+){0,2})"),
     _caseless_labelled_name),
    # Ages over 89 ("92 years old", "93 yo", "95 y", "95y"; "95 y/n" is not one).
    ("age", re.compile(r"(?i)\b(?:" + AGE_NUM + "|" + AGE_WORD + r")\s*-?\s*(?:years?(?:[\s-]*old)?|yrs?|y/o|y\.?o\.?|yo"
                       r"|y\.?(?![\w/]))(?![\w])"), _age90),
    # "(?![\d.+])" keeps "aged 90+" from matching again.
    ("age", re.compile(r"(?i)\b(?P<label>age[ds]?)\s*[:=]?\s*(?:" + AGE_NUM + r"(?![\d.+])|" + AGE_WORD + r"\b)"), _age_label),
    # "92F" or "92 M" at the start of a cell or after "a"/"an" ("a 92F with CHF"); a
    # temperature ("temp 98F") has neither.
    ("age", re.compile(r"(?:^\s*|(?<=\b[Aa] )|(?<=\b[Aa]n ))(?P<v>" + AGE_NUM + r")(?=\s?[MF](?![\w]))"), _keep_label("90+")),
    # "pt is 91", "she was 93", unless a unit follows ("he is 95 kg").
    ("age", re.compile(r"(?i)\b(?:pt|patient|he|she|who)\s+(?:is|was)\s+(?P<v>" + AGE_NUM + r")(?![\d.%+])"
                       r"(?!\s*(?:%|percent|kg|kgs|lbs?|pounds|cm|mm|mg|bpm|beats|mmhg|degrees|°)(?![a-z]))"),
     _keep_label("90+")),
    # "in her 90s", "in his late nineties"; "in the 90s" (a blood pressure or a saturation) is left alone.
    ("age", re.compile(r"(?i)\bin\s+(?:his|her|their)\s+(?P<v>(?:(?:early|mid|late)[\s-]+)?(?:9\d'?s|nineties|1\d\d'?s|hundreds))(?![\w])"),
     _keep_label("90+")),
    ("age", re.compile(r"(?i)\b(?:super)?(?:nonagenarian|centenarian)s?\b"), "[90_OR_OLDER]"),
    # Photographs and biometric templates.
    # Round 7: the path before a file name is bounded, so a long cell of slashes ("1/1/1/...") takes linear time.
    ("photo", re.compile(r"(?i)(?<![\w.-])[\w./\\~:-]{0,255}[\w-]\.(?:jpe?g|png|gif|bmp|tiff?|heic|heif|webp|dcm|dicom)(?![\w])"), "[IMAGE_FILE]"),
    ("biometric", re.compile(r"(?i)(?<![0-9a-f])[0-9a-f]{32,}(?![0-9a-f])"), "[BIOMETRIC_OR_CODE]"),
    ("biometric", re.compile(r"(?<![A-Za-z0-9+/=])(?=[A-Za-z0-9+/]*\d)(?=[A-Za-z0-9+/]*[A-Za-z])[A-Za-z0-9+/]{40,}={0,2}(?![A-Za-z0-9+/=])"), "[BIOMETRIC_OR_CODE]"),
    # Any other unique identifying number or code, also with thousands separators
    # ("274,365,867"), which a nine-digit number written as money would otherwise dodge.
    ("code", re.compile(r"(?<![\d.])\d{9,}(?![\d.])"), _long_number),
    ("code", re.compile(r"(?<![\d.,])\d{1,3}(?:,\d{3}){2,}(?![\d,]|\.\d)"),
     lambda m: "[ID]" if len(_digits(m.group(0))) >= 9 else None),
    ("code", re.compile(r"(?<![\w-])[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+(?![\w-])|(?<![\w-])(?=[A-Za-z]*\d)(?=\d*[A-Za-z])[A-Za-z0-9]{6,}(?![\w-])"), _code),
]

# ================================================================ dates in any script (round 8)
# Letters that keep no accent to drop under NFKD (ø, æ, ı, ł, đ, œ, þ, ð), read as the letters they resemble.
LETTERS_WITHOUT_DECOMPOSITION = str.maketrans({"\u00f8": "o", "\u00d8": "O", "\u00e6": "ae", "\u00c6": "Ae",
                                               "\u0131": "i", "\u0142": "l", "\u0141": "L", "\u0111": "d",
                                               "\u0110": "D", "\u0153": "oe", "\u0152": "Oe",
                                               "\u00fe": "th", "\u00f0": "d"})
# One definition of a date, which cells and column names share. Round 8 found column names that held a
# full date written in Chinese, Japanese, Korean, Vietnamese or Malay (2019年3月14日, 2019년 3월 14일,
# 14 tháng 3 năm 2019, 14 Mac 2019, R1.5.1) copied verbatim to the output, because the column-name check
# read 年, 月 and 日 as ordinary column words and the cell patterns above read only Latin month names
# and ASCII digits. Rather than add those strings, the text is folded first (compatibility forms such as
# full-width digits and ㋿, every script's decimal digits written as ASCII, accents and vowel marks of
# Latin, Greek, Cyrillic, Arabic and Hebrew letters dropped), and one set of date grammars reads it:
# year, month and day markers (年 月 日 号, 년 월 일), Japanese eras (令和1年5月1日, 令和元年, R1.5.1,
# H31.4.30), Vietnamese tháng and năm, Chinese numerals (二〇一九年三月十四日), month names of 25
# languages in nine scripts beside a day or a year (14 Mac 2019, 14 марта 2019, 14 มีนาคม 2562), and
# numeric dates with a year of any calendar (2562-03-14, 1398/12/23, 2019. 3. 14.). The Scrubber
# replaces each date of two or more elements in kept text by its Gregorian year (or [DATE] when the
# calendar's year cannot be read as one), and the column-name check refuses a column name that holds one
# and withholds a column name holding a month or a day alone (3月, 3월, tháng 3, 14日).
_DATE_MARKS = re.compile("[\u0300-\u036f\u1ab0-\u1aff\u1dc0-\u1dff\u20d0-\u20ff\ufe20-\ufe2f"
                         "\u0591-\u05c7\u064b-\u065f\u0670\u093c]")


def _date_fold_char(c: str) -> str:
    o = ord(c)
    if 0xAC00 <= o <= 0xD7A3 or 0x3040 <= o <= 0x30FF:
        return c  # Hangul syllables and kana keep their form (NFKD would split them)
    out = []
    for d in unicodedata.normalize("NFKD", c):
        if unicodedata.category(d) == "Nd":
            out.append(str(unicodedata.digit(d)))
        elif not _DATE_MARKS.match(d):
            out.append(d)
    return "".join(out).translate(LETTERS_WITHOUT_DECOMPOSITION)


def fold_for_dates(text: str) -> tuple[str, list[int] | None]:
    """The text as the date grammars read it, and the position in `text` of each folded character
    (None when nothing changed, for ASCII text)."""
    if text.isascii():
        return text, None
    chars: list[str] = []
    index: list[int] = []
    for i, c in enumerate(text):
        for ch in (c if c.isascii() else _date_fold_char(c)):
            chars.append(ch)
            index.append(i)
    return "".join(chars), index


# Month names, folded as above (accents and vowel marks dropped), one language a line, months in order
# and the spellings of a month separated by "/". English and the languages the patterns above read are
# here too, so a column name is read by one table.
_MONTH_NAME_LINES = """
january/jan|february/feb|march/mar|april/apr|may|june/jun|july/jul|august/aug|september/sept/sep|october/oct|november/nov|december/dec
janvier/janv|fevrier/fevr/fev|mars|avril/avr|mai|juin|juillet/juil|aout|septembre/sept|octobre/oct|novembre/nov|decembre/dec
januar/janner/jaenner/jan|februar/feber/feb|marz/maerz/mrz/mar|april/apr|mai|juni/jun|juli/jul|august/aug|september/sept/sep|oktober/okt|november/nov|dezember/dez
enero/ene|febrero/feb|marzo/mar|abril/abr|mayo|junio/jun|julio/jul|agosto/ago|septiembre/setiembre/sept/set/sep|octubre/oct|noviembre/nov|diciembre/dic
gennaio/gen|febbraio/feb|marzo/mar|aprile/apr|maggio/mag|giugno/giu|luglio/lug|agosto/ago|settembre/set|ottobre/ott|novembre/nov|dicembre/dic
janeiro/jan|fevereiro/fev|marco/mar|abril/abr|maio/mai|junho/jun|julho/jul|agosto/ago|setembro/set|outubro/out|novembro/nov|dezembro/dez
januari/jan|februari/feb|maart/mrt|april/apr|mei|juni/jun|juli/jul|augustus/aug|september/sept/sep|oktober/okt|november/nov|december/dec
januari/jan|februari/feb|mac|april/apr|mei|jun|julai/jul|ogos/ogo|september/sep|oktober/okt|november/nov|disember/dis
januari/jan|februari/feb|maret/mar|april/apr|mei|juni/jun|juli/jul|agustus/agu/ags/agt|september/sep|oktober/okt|november/nov|desember/des
enero/ene|pebrero/peb|marso/mar|abril/abr|mayo|hunyo/hun|hulyo/hul|agosto/ago|setyembre/set|oktubre/okt|nobyembre/nob|disyembre/dis
ocak/oca|subat/sub|mart/mar|nisan/nis|mayis/may|haziran/haz|temmuz/tem|agustos/agu|eylul/eyl|ekim/eki|kasim/kas|aralik/ara
styczen/stycznia/sty|luty/lutego/lut|marzec/marca/mar|kwiecien/kwietnia/kwi|maj/maja|czerwiec/czerwca/cze|lipiec/lipca/lip|sierpien/sierpnia/sie|wrzesien/wrzesnia/wrz|pazdziernik/pazdziernika/paz|listopad/listopada/lis|grudzien/grudnia/gru
leden/ledna/led|unor/unora/uno|brezen/brezna/bre|duben/dubna/dub|kveten/kvetna/kve|cerven/cervna/cvn|cervenec/cervence/cvc|srpen/srpna/srp|zari/zar|rijen/rijna/rij|listopad/listopadu/lis|prosinec/prosince/pro
januari/januar/jan|februari/februar/feb|mars/marts/mar|april/apr|maj/mai|juni/jun|juli/jul|augusti/august/aug|september/sep|oktober/okt|november/nov|december/desember/dec/des
tammikuu/tammikuuta/tammik|helmikuu/helmikuuta/helmik|maaliskuu/maaliskuuta/maalisk|huhtikuu/huhtikuuta/huhtik|toukokuu/toukokuuta/toukok|kesakuu/kesakuuta/kesak|heinakuu/heinakuuta/heinak|elokuu/elokuuta/elok|syyskuu/syyskuuta/syysk|lokakuu/lokakuuta/lokak|marraskuu/marraskuuta/marrask|joulukuu/joulukuuta/jouluk
januar/jan|februar/febr/feb|marcius/marc/mar|aprilis/apr|majus/maj|junius/jun|julius/jul|augusztus/aug|szeptember/szept/sze|oktober/okt|november/nov|december/dec
ianuarie/ian|februarie/feb|martie/mar|aprilie/apr|mai|iunie/iun|iulie/iul|august/aug|septembrie/sept/sep|octombrie/oct|noiembrie/noi|decembrie/dec
январь/января/янв|февраль/февраля/фев|март/марта|апрель/апреля/апр|май/мая|июнь/июня/июн|июль/июля/июл|август/августа/авг|сентябрь/сентября/сен/сент|октябрь/октября/окт|ноябрь/ноября/ноя|декабрь/декабря/дек
січень/січня/січ|лютий/лютого/лют|березень/березня/бер|квітень/квітня/квіт|травень/травня/трав|червень/червня/черв|липень/липня/лип|серпень/серпня/серп|вересень/вересня/вер|жовтень/жовтня/жовт|листопад/листопада/лист|грудень/грудня/груд
ιανουαριος/ιανουαριου/ιαν|φεβρουαριος/φεβρουαριου/φεβ|μαρτιος/μαρτιου/μαρ|απριλιος/απριλιου/απρ|μαιος/μαιου/μαι|ιουνιος/ιουνιου/ιουν|ιουλιος/ιουλιου/ιουλ|αυγουστος/αυγουστου/αυγ|σεπτεμβριος/σεπτεμβριου/σεπ|οκτωβριος/οκτωβριου/οκτ|νοεμβριος/νοεμβριου/νοε|δεκεμβριος/δεκεμβριου/δεκ
يناير|فبراير|مارس|ابريل|مايو|يونيو/يونيه|يوليو/يوليه|اغسطس|سبتمبر|اكتوبر|نوفمبر|ديسمبر
كانون الثاني|شباط|اذار|نيسان|ايار|حزيران|تموز|اب|ايلول|تشرين الاول|تشرين الثاني|كانون الاول
ژانویه|فوریه|مارس|اوریل|مه|ژوئن|ژوئیه|اوت|سپتامبر|اکتبر|نوامبر|دسامبر
ינואר|פברואר|מרץ/מרס|אפריל|מאי|יוני|יולי|אוגוסט|ספטמבר|אוקטובר|נובמבר|דצמבר
जनवरी|फरवरी|मार्च|अप्रैल/अप्रेल|मई|जून|जुलाई|अगस्त|सितंबर/सितम्बर|अक्टूबर/अक्तूबर|नवंबर/नवम्बर|दिसंबर/दिसम्बर
""".strip().splitlines()
# Thai months, whose years are Buddhist (2562 is 2019), and the Persian (Jalali) months, whose years are
# not read as Gregorian ones.
_THAI_MONTH_LINE = ("มกราคม/ม.ค.|กุมภาพันธ์/ก.พ.|มีนาคม/มี.ค.|เมษายน/เม.ย.|พฤษภาคม/พ.ค.|มิถุนายน/มิ.ย.|กรกฎาคม/ก.ค."
                    "|สิงหาคม/ส.ค.|กันยายน/ก.ย.|ตุลาคม/ต.ค.|พฤศจิกายน/พ.ย.|ธันวาคม/ธ.ค.")
_JALALI_MONTH_LINE = "فروردین|اردیبهشت|خرداد|تیر|مرداد/امرداد|شهریور|مهر|ابان|اذر|دی|بهمن|اسفند"


def _month_names() -> dict[str, tuple[int, str]]:
    """Each folded month name and its (month, calendar)."""
    out: dict[str, tuple[int, str]] = {}
    lines = [(line, "gregorian") for line in _MONTH_NAME_LINES] + [(_THAI_MONTH_LINE, "thai"),
                                                                    (_JALALI_MONTH_LINE, "jalali")]
    for line, calendar in lines:
        for month, names in enumerate(line.split("|"), start=1):
            for name in names.split("/"):
                folded = fold_for_dates(name)[0].casefold()
                if calendar == "gregorian" and any("\u0590" <= c <= "\u05ff" for c in folded):
                    for prefix in ("", "ב", "ל", "ב-"):  # Hebrew writes "in" before a month: 14 במרץ 2019
                        out.setdefault(prefix + folded, (month, calendar))
                    continue
                out.setdefault(folded, (month, calendar))
    return out


MONTH_NAMES = _month_names()
# A name of three letters or fewer (mar, mai, des, set, out, мая, מאי) is also an ordinary word or an
# abbreviation of one, and so is Mayo (a clinical score): it is a month only with both a day and a year
# beside it.
_WEAK_MONTH_NAMES = frozenset({"mayo"})
_MONTH_NAME_ALT = "|".join(re.escape(n) for n in sorted(MONTH_NAMES, key=len, reverse=True))
_CJK_NUMERAL = "[〇零一二三四五六七八九十廿卅]"
_CJK_DIGIT_VALUES = {"〇": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_ERAS = {"明治": (1867, 45), "大正": (1911, 15), "昭和": (1925, 64), "平成": (1988, 31), "令和": (2018, None),
         "明": (1867, 45), "大": (1911, 15), "昭": (1925, 64), "平": (1988, 31), "令": (2018, None),
         "M": (1867, 45), "T": (1911, 15), "S": (1925, 64), "H": (1988, 31), "R": (2018, None)}
_VI_SPELLED_MONTHS = {"gieng": 1, "mot": 1, "hai": 2, "ba": 3, "tu": 4, "bon": 4, "nam": 5, "sau": 6, "bay": 7,
                      "tam": 8, "chin": 9, "muoi": 10, "muoi mot": 11, "muoi hai": 12, "chap": 12}
_VI_MONTH = r"(?:\d{1,2}|muoi\s+(?:mot|hai)|gieng|chap|mot|hai|ba|tu|bon|nam|sau|bay|tam|chin|muoi)"
_NUM = r"(?:\d{1,4}|" + _CJK_NUMERAL + r"{1,4}|元)"
_LETTER_BEFORE = r"(?<![^\W\d_])"
_LETTER_AFTER = r"(?![^\W\d_])"
# Round 9: the Roman numerals of the twelve months, longest first so that VIII is not read as VII.
_ROMAN_MONTHS = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10, "xi": 11,
                 "xii": 12}
_ROMAN_MONTH = "(?:" + "|".join(sorted(_ROMAN_MONTHS, key=len, reverse=True)) + ")(?![a-z])"
_ROMAN_MONTH_LONG = "(?:" + "|".join(sorted((r for r in _ROMAN_MONTHS if len(r) > 1), key=len, reverse=True)) + ")(?![a-z])"
# Each grammar names the elements it holds: y (a year), m (a month), d (a day), era, mon (a month name),
# vm (a Vietnamese month) and cal (a calendar, for numeric years).
_DATE_GRAMMARS = [
    # Year, month and day markers: 2019年3月14日, 令和元年5月1日, 2019년 3월 14일, 二〇一九年三月十四日, 19年3月.
    re.compile(r"(?:(?P<era>明治|大正|昭和|平成|令和)\s*)?(?P<y>" + _NUM + r")\s*[年년]\s*(?P<m>\d{1,2}|"
               + _CJK_NUMERAL + r"{1,3})\s*[月월](?:\s*(?P<d>\d{1,2}|" + _CJK_NUMERAL + r"{1,3})\s*[日号號일])?"),
    # A month and a day: 3月14日, 3월 14일, 三月十四日.
    re.compile(r"(?<![\d年년])(?P<m>\d{1,2}|" + _CJK_NUMERAL + r"{1,3})\s*[月월]\s*(?P<d>\d{1,2}|" + _CJK_NUMERAL
               + r"{1,3})\s*[日号號일]"),
    # A Japanese era with separators: R1.5.1, H31/4/30, 令和1.5.1, 令和1-5, 平31.4.30 (a Latin era letter
    # only with a dot or a slash and all three parts, since S1-2-3 also names a sample).
    re.compile(r"(?<![A-Za-z0-9])(?P<era>[MTSHR])\s?(?P<y>\d{1,2})(?P<sep>[./])(?P<m>\d{1,2})(?P=sep)(?P<d>\d{1,2})"
               r"(?![\d])"),
    re.compile(r"(?P<era>明治|大正|昭和|平成|令和|[明大昭平令])\s*(?P<y>\d{1,2}|元)(?P<sep>[./-])(?P<m>\d{1,2})"
               r"(?:(?P=sep)(?P<d>\d{1,2}))?(?!\d)"),
    # Vietnamese: ngày 14 tháng 3 năm 2019, 14 tháng 3, 2019, tháng 3 năm 2019, tháng 3/2019, 14 thg 3.
    re.compile(r"(?i)(?:(?<![^\W\d_])ngay\s+)?(?<!\d)(?P<d>\d{1,2})\s+(?:thang|thg)\s+(?P<vm>" + _VI_MONTH
               + r")(?![^\W_])(?:\s*,?\s*(?:(?:nam|n)\s+)?(?P<y>\d{4})(?!\d)"
               r"|(?!\s*(?:tuan|ngay|gio|phut|lan|vien|lieu|tuoi)\b))"),
    re.compile(r"(?i)(?<!\d)(?<!\d\s)(?<![^\W\d_])(?:thang|thg)\s+(?P<vm>" + _VI_MONTH + r")\s*(?:[/-]|,?\s*nam)\s*"
               r"(?P<y>\d{4})(?!\d)"),
    # A month name beside a day, a year or both, in any of the languages above: 14 Mac 2019, 14hb Mac 2019,
    # 14. März 2019, 14 марта 2019 г., 14 במרץ 2019, 14 มีนาคม 2562, Mac 2019, Agustus 14, 2019. A Latin name
    # takes a separator before a number after it: SEPT9 and MARCH5 are gene symbols (withheld in a column name
    # as a month name, as round 5 withholds them).
    re.compile(r"(?i)(?<![\d.,/])(?P<d>\d{1,2})(?:\s*(?:\.|º|°|er|hb|-?(?:st|nd|rd|th)))?[\s\-/.]*"
               r"(?:(?:de|di|du|van|of)\s+)?" + _LETTER_BEFORE + r"(?P<mon>" + _MONTH_NAME_ALT + r")" + _LETTER_AFTER
               + r"\.?(?:[\s\-/.,]*(?:(?:de|del|di|of|พ\.ศ\.|ค\.ศ\.)\s*)?(?P<y>\d{4})(?!\d)" + TIME + ")?"),
    re.compile(r"(?i)" + _LETTER_BEFORE + r"(?P<mon>" + _MONTH_NAME_ALT + r")" + _LETTER_AFTER
               + r"(?:[\s\-/.,]+|(?<![A-Za-z]))(?:(?P<d>\d{1,2})(?!\d)(?:st|nd|rd|th)?[\s,\-/.]*)?"
               r"(?:(?:de|del|di|of|พ\.ศ\.|ค\.ศ\.)\s*)?(?P<y>\d{4})(?!\d)" + TIME),
    re.compile(r"(?i)" + _LETTER_BEFORE + r"(?P<mon>" + _MONTH_NAME_ALT + r")" + _LETTER_AFTER
               + r"(?:[\s.]+|(?<![A-Za-z]))(?P<d>\d{1,2})(?:st|nd|rd|th)?(?![\d.,:/])"),
    # Round 9: a month name or abbreviation of any language above with a day and a two-digit year joined by one
    # separator (14-Paz-19, 14-Uno-19, 14/Kve/19, 14.Mar.19): a day, a month and a year, read as [DATE] in cells
    # and refused in a column name.
    re.compile(r"(?i)(?<![\d.,/])(?P<d>\d{1,2})(?P<sep>[-/.])" + _LETTER_BEFORE + r"(?P<mon>" + _MONTH_NAME_ALT + r")"
               + _LETTER_AFTER + r"\.?(?P=sep)(?P<y>\d{2})(?![\d.,/])"),
    # Round 9: a month written as a Roman numeral (I to XII, in either case), as East European and Latin American
    # dates write it: with a day and a year (14.III.2019, 14/III/2019, 14-iii-2019, 5 IV 2019; a numeral of one
    # letter only with a dot, a slash or a hyphen), or with a year joined by one of those (III/2019, III.2019,
    # 2019.III, 2019-III).
    re.compile(r"(?i)(?<![\w.,/-])(?P<d>\d{1,2})(?:(?P<sep>\s*[./-]\s*)(?P<rm>" + _ROMAN_MONTH + r")(?P=sep)"
               r"|\s+(?P<rm2>" + _ROMAN_MONTH_LONG + r")\s+)(?P<y>\d{4})(?![\d])"),
    re.compile(r"(?i)(?<![\w.,/-])(?P<rm>" + _ROMAN_MONTH + r")\s*[./-]\s*(?P<y>\d{4})(?![\d])"),
    re.compile(r"(?i)(?<![\w.,/-])(?P<y>\d{4})\s*[./-]\s*(?P<rm>" + _ROMAN_MONTH + r")(?![\w])(?![./-]\s*\d)"),
    # Numeric dates of three parts whose year any calendar may write (2562-03-14, 1398/12/23, 14/03/2562,
    # 3/14/2562), and the Korean dotted form with spaces (2019. 3. 14.). A month and a year alone are read
    # only in Gregorian years, by the patterns above: 3.2019 and 1/1500 are also a decimal and a dilution.
    re.compile(r"(?<![\d./-])(?P<y>\d{4})(?P<sep>[./-]\s?)(?P<m>\d{1,2})(?P=sep)(?P<d>\d{1,2})\.?" + TIME + r"(?![\d])"),
    re.compile(r"(?<![\d./-])(?P<d>\d{1,2})(?P<sep>[./-])(?P<m>\d{1,2})(?P=sep)(?P<y>\d{4})" + TIME + r"(?![\d])"),
]
# A month or a day alone, which a column name may not hold either (round 8): 3月, 3월, tháng 3, 14日, 14일,
# a month name of another language as a word of its own. A number of months or days (3个月, 3ヶ月,
# 3개월, 3 tháng, 7日間, 14일째, 第14日) is a duration or a study day, not a date element.
_DATE_PART_GRAMMARS = [
    ("m", re.compile(r"(?<![\d年년第])(?P<m>\d{1,2}|" + _CJK_NUMERAL + r"{1,3})\s*[月월](?![龄齢齡]|[日号號일])")),
    ("d", re.compile(r"(?<![\d月월第])(?P<d>\d{1,2}|" + _CJK_NUMERAL + r"{1,3})\s*[日일]"
                     r"(?![目間间째간차후後后前전內内이龄齢齡量回次\d])")),
    ("m", re.compile(r"(?i)(?<!\d)(?<!\d\s)(?<![^\W\d_])(?:thang|thg)\s+(?P<vm>" + _VI_MONTH + r")(?![^\W_])")),
    ("m", re.compile(r"(?i)" + _LETTER_BEFORE + r"(?P<mon>" + _MONTH_NAME_ALT + r")" + _LETTER_AFTER)),
]


def _cjk_number(s: str) -> int | None:
    """1 to 9999 written with digits, with Chinese numerals (三, 十四, 二十一, 廿一, 二〇一九) or 元 (the
    first year of an era)."""
    if s.isdigit():
        return int(s)
    if s == "元":
        return 1
    if s and all(c in _CJK_DIGIT_VALUES for c in s):
        return int("".join(str(_CJK_DIGIT_VALUES[c]) for c in s)) if len(s) > 1 else _CJK_DIGIT_VALUES[s]
    s = s.replace("廿", "二十").replace("卅", "三十")
    m = re.fullmatch(r"([一二三四五六七八九])?十([一二三四五六七八九])?", s)
    if m:
        return (_CJK_DIGIT_VALUES[m.group(1)] if m.group(1) else 1) * 10 + (_CJK_DIGIT_VALUES[m.group(2)]
                                                                             if m.group(2) else 0)
    return None


class DateHit:
    """A date found in a text: its span in the original text, its elements and its Gregorian year (None when
    it has no year, or a year of a calendar this script does not convert)."""

    def __init__(self, start: int, end: int, text: str, elements: int, year: int | None):
        self.start, self.end, self.text, self.elements, self.year = start, end, text, elements, year

    def group(self, _index: int = 0) -> str:
        return self.text


def _hit_elements(m: re.Match, reference_year: int) -> tuple[int, int | None] | None:
    """(number of elements, Gregorian year) of a grammar match that is a valid date, else None."""
    g = m.groupdict()
    month = day = year = None
    calendar = "gregorian"
    if g.get("mon"):
        name = g["mon"].casefold()
        if name not in MONTH_NAMES:
            return None
        month, calendar = MONTH_NAMES[name]
    elif g.get("vm"):
        vm = re.sub(r"\s+", " ", g["vm"].lower())
        month = int(vm) if vm.isdigit() else _VI_SPELLED_MONTHS.get(vm)
    elif g.get("rm") or g.get("rm2"):
        month = _ROMAN_MONTHS[(g.get("rm") or g.get("rm2")).lower()]
    elif g.get("m"):
        month = _cjk_number(g["m"])
    if g.get("d"):
        day = _cjk_number(g["d"])
    if g.get("sep") is not None and month is not None and day is not None and not 1 <= month <= 12 \
            and 1 <= day <= 12:
        month, day = day, month  # a numeric date in the other order (3/14/2562)
    if month is None or not 1 <= month <= 12 or (day is not None and not 1 <= day <= 31):
        return None
    era = g.get("era")
    raw_year = g.get("y")
    if raw_year:
        n = _cjk_number(raw_year)
        if n is None:
            return None
        if era:
            start, last = _ERAS[era]
            if not 1 <= n <= (last if last is not None else reference_year - start):
                return None
            if len(era) == 1 and not era.isascii() and day is None:
                return None  # 大, 平, ... alone are words: a single-character era needs a day
            year = start + n
        elif (raw_year.isdigit() and len(raw_year) not in (2, 4)) or (not raw_year.isdigit() and len(raw_year) != 4):
            return None  # a number of years (3年3月), not a year
        elif calendar == "thai" and 2343 <= n <= reference_year + 553:
            year = n - 543  # a Buddhist year
        elif calendar != "jalali" and len(raw_year) == 4 and 1800 <= n <= reference_year + 10:
            year = n
        elif len(raw_year) == 4 and not 1300 <= n <= 2999:
            return None  # not a year of any calendar this script reads
    elif era:
        return None
    if g.get("mon") and (len(g["mon"]) <= 3 or g["mon"].casefold() in _WEAK_MONTH_NAMES) and not (day and raw_year):
        return None  # a short name is a month only with a day and a year beside it
    return 1 + (day is not None) + bool(raw_year), year


def find_dates(text: str, reference_year: int, parts: bool = False) -> list[DateHit]:
    """The dates written in `text` (see above), longest first where two overlap. With `parts`, a month or a
    day alone is returned too, as a hit of one element."""
    s = str(text)
    if not s or not any(c.isdigit() or "\u3007" <= c <= "\u9fff" or c in "元" for c in s) and not parts:
        return []
    folded, index = fold_for_dates(s)
    found: list[tuple[int, int, int, int | None]] = []
    for rx in _DATE_GRAMMARS:
        for m in rx.finditer(folded):
            got = _hit_elements(m, reference_year)
            if got and got[0] >= 2:
                found.append((m.start(), m.end(), got[0], got[1]))
    if parts:
        for kind, rx in _DATE_PART_GRAMMARS:
            for m in rx.finditer(folded):
                g = m.groupdict()
                if g.get("mon"):
                    name = g["mon"].casefold()
                    if name not in MONTH_NAMES or len(name) <= 3 or name in _WEAK_MONTH_NAMES:
                        continue
                elif g.get("vm"):
                    vm = re.sub(r"\s+", " ", g["vm"].lower())
                    if not 1 <= (int(vm) if vm.isdigit() else _VI_SPELLED_MONTHS.get(vm, 0)) <= 12:
                        continue
                else:
                    n = _cjk_number(g.get("m") or g.get("d") or "")
                    if n is None or not 1 <= n <= (12 if kind == "m" else 31):
                        continue
                found.append((m.start(), m.end(), 1, None))
    found.sort(key=lambda h: (h[0], -(h[1] - h[0]), -h[2]))
    hits: list[DateHit] = []
    end = -1
    for a, b, elements, year in found:
        if a < end:
            continue
        end = b
        if index is None:
            start, stop = a, b
        else:
            start, stop = index[a], index[b - 1] + 1
            while stop < len(s) and not _date_fold_char(s[stop]):
                stop += 1  # a mark the fold dropped belongs to the letter before it
        hits.append(DateHit(start, stop, s[start:stop], elements, year))
    return hits


class DatesInAnyScript:
    """The date grammars above as an entry of the Scrubber's patterns: it has the `sub` of a compiled pattern,
    and replaces each date of two or more elements by its Gregorian year, capped like every other year, or
    by [DATE] when it has none."""

    def __init__(self, reference_year: int):
        self.reference_year = reference_year

    def sub(self, repl, text: str) -> str:
        hits = find_dates(text, self.reference_year)
        if not hits:
            return text
        out, last = [], 0
        for h in hits:
            out.append(text[last:h.start])
            out.append(repl(h))
            last = h.end
        out.append(text[last:])
        return "".join(out)

    def replacement(self, hit: DateHit) -> str:
        return cap_old_year(str(hit.year), self.reference_year) if hit.year else "[DATE]"
# END COPY phi-deidentification/scripts/safe_harbor.py: patterns and dates
