"""Algeria: the 69 wilayas, and higher-education institutions by wilaya number.

Institution names follow the ministry's network page (mesrs.dz/en/university-network).
That page does not give a wilaya for every school, so some placements were assigned by hand.
Have someone check this file before launch. To add an institution, add it to its wilaya.
"""
_FR = """Adrar|Chlef|Laghouat|Oum El Bouaghi|Batna|Béjaïa|Biskra|Béchar|Blida|Bouira|Tamanrasset|Tébessa|Tlemcen|Tiaret|Tizi Ouzou|Alger|Djelfa|Jijel|Sétif|Saïda|Skikda|Sidi Bel Abbès|Annaba|Guelma|Constantine|Médéa|Mostaganem|M'Sila|Mascara|Ouargla|Oran|El Bayadh|Illizi|Bordj Bou Arréridj|Boumerdès|El Tarf|Tindouf|Tissemsilt|El Oued|Khenchela|Souk Ahras|Tipaza|Mila|Aïn Defla|Naâma|Aïn Témouchent|Ghardaïa|Relizane|Timimoun|Bordj Badji Mokhtar|Ouled Djellal|Béni Abbès|In Salah|In Guezzam|Touggourt|Djanet|El M'Ghair|El Menia|Aflou|Barika|El Kantara|Bir El Ater|El Aricha|Ksar Chellala|Aïn Oussera|Messaad|Ksar El Boukhari|Bou Saâda|El Abiodh Sidi Cheikh"""
_AR = """أدرار|الشلف|الأغواط|أم البواقي|باتنة|بجاية|بسكرة|بشار|البليدة|البويرة|تمنراست|تبسة|تلمسان|تيارت|تيزي وزو|الجزائر|الجلفة|جيجل|سطيف|سعيدة|سكيكدة|سيدي بلعباس|عنابة|قالمة|قسنطينة|المدية|مستغانم|المسيلة|معسكر|ورقلة|وهران|البيض|إليزي|برج بوعريريج|بومرداس|الطارف|تندوف|تيسمسيلت|الوادي|خنشلة|سوق أهراس|تيبازة|ميلة|عين الدفلى|النعامة|عين تموشنت|غرداية|غليزان|تيميمون|برج باجي مختار|أولاد جلال|بني عباس|عين صالح|عين قزام|تقرت|جانت|المغير|المنيعة|أفلو|بريكة|القنطرة|بئر العاتر|العريشة|قصر الشلالة|عين وسارة|مسعد|قصر البخاري|بوسعادة|الأبيض سيدي الشيخ"""

# number: (French, Arabic)
WILAYAS = {i: pair for i, pair in enumerate(zip(_FR.split("|"), _AR.split("|")), 1)}
assert len(WILAYAS) == 69

_I = {
 1: "Université d'Adrar – Ahmed Draya",
 2: "Université de Chlef – Hassiba Benbouali",
 3: "Université de Laghouat – Amar Telidji|ENS de Laghouat",
 4: "Université d'Oum El Bouaghi – Larbi Ben M'hidi",
 5: "Université Batna 1 – Hadj Lakhdar|Université Batna 2 – Mostefa Ben Boulaïd|ENS des Énergies Renouvelables, Environnement et Développement Durable",
 6: "Université de Béjaïa – Abderrahmane Mira|ESTIN – École Supérieure en Sciences et Technologies de l'Informatique et du Numérique",
 7: "Université de Biskra – Mohamed Khider",
 8: "Université de Béchar – Mohamed Tahri|ENS de Béchar",
 9: "Université Blida 1 – Saad Dahlab|Université Blida 2 – Lounici Ali|ENS d'Hydraulique",
 10: "Université de Bouira – Akli Mohand Oulhadj",
 11: "Université de Tamanrasset",
 12: "Université de Tébessa – Larbi Tébessi",
 13: "Université de Tlemcen – Abou Bekr Belkaïd|Centre Universitaire de Maghnia|ESSA de Tlemcen|ESM de Tlemcen",
 14: "Université de Tiaret – Ibn Khaldoun",
 15: "Université de Tizi Ouzou – Mouloud Mammeri|EMTO (privé)",
 16: "Université Alger 1 – Benyoucef Benkhedda|Université Alger 2 – Abou El Kacem Saâdallah|Université Alger 3 – Brahim Soltane Chaibout|USTHB – Houari Boumediène|Université de la Formation Continue|École Nationale Polytechnique|EPAU – Architecture et Urbanisme|ENSA – Agronomie|École Nationale Supérieure Vétérinaire|ESI – Informatique|ENSIA – Intelligence Artificielle|ENS de Mathématiques|ENS des Travaux Publics|ENS de Journalisme et des Sciences de l'Information|ENS de Sciences Politiques|ENSSMAL – Sciences de la Mer|ENS de Bouzaréah|ENS de Kouba|MDI Algiers Business School (privé)|INSIM (privé)",
 17: "Université de Djelfa – Ziane Achour",
 18: "Université de Jijel – Mohammed Seddik Ben Yahia",
 19: "Université Sétif 1 – Ferhat Abbas|Université Sétif 2 – Mohamed Lamine Debaghine|ENS de Sétif",
 20: "Université de Saïda – Moulay Tahar|ENS de Saïda",
 21: "Université de Skikda – 20 Août 1955|ENS d'Enseignement Technologique",
 22: "Université de Sidi Bel Abbès – Djillali Liabès|ESI de Sidi Bel Abbès",
 23: "Université d'Annaba – Badji Mokhtar|ENS des Mines et de la Métallurgie|ESSG d'Annaba|ESTI d'Annaba",
 24: "Université de Guelma – 8 Mai 1945",
 25: "Université Constantine 1 – Frères Mentouri|Université Constantine 2 – Abdelhamid Mehri|Université Constantine 3 – Salah Boubnider|Université Émir Abdelkader des Sciences Islamiques|ENS Polytechnique de Constantine|ENS de Biotechnologie|ENS de Constantine – Assia Djebar",
 26: "Université de Médéa – Yahia Farès",
 27: "Université de Mostaganem – Abdelhamid Ibn Badis|ESA de Mostaganem|ENS de Mostaganem",
 28: "Université de M'Sila – Mohamed Boudiaf",
 29: "Université de Mascara – Mustapha Stambouli",
 30: "Université de Ouargla – Kasdi Merbah|ENS de Ouargla",
 31: "Université Oran 1 – Ahmed Ben Bella|Université Oran 2 – Mohamed Ben Ahmed|USTO – Mohamed Boudiaf|ENP d'Oran – Maurice Audin|ENS d'Oran|ESE d'Oran|ESGEE d'Oran|ESSB d'Oran",
 32: "Centre Universitaire d'El Bayadh – Nour Bachir",
 33: "Centre Universitaire d'Illizi",
 34: "Université de Bordj Bou Arréridj – Mohamed Bachir El Ibrahimi",
 35: "Université de Boumerdès – M'hamed Bougara",
 36: "Université d'El Tarf – Chadli Bendjedid",
 37: "Université de Tindouf – Ali Kafi",
 38: "Université de Tissemsilt",
 39: "Université d'El Oued – Hamma Lakhdar|École Supérieure d'Agriculture Saharienne",
 40: "Université de Khenchela – Abbas Laghrour|ENS des Forêts",
 41: "Université de Souk Ahras – Mohamed Chérif Messaadia",
 42: "Université de Tipaza – Abdallah Morsli",
 43: "Université de Mila – Abdelhafid Boussouf",
 44: "Université de Khemis Miliana – Djilali Bounaama",
 45: "Université de Naâma – Salhi Ahmed",
 46: "Université d'Aïn Témouchent",
 47: "Université de Ghardaïa",
 48: "Université de Relizane",
 59: "Centre Universitaire d'Aflou",
 60: "Centre Universitaire de Barika – Si El Haouès",
 68: "ENS de Bou Saâda",
}
INSTITUTIONS = {n: _I[n].split("|") if n in _I else [] for n in WILAYAS}
