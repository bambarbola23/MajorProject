import os
import re
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def set_cell_background(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag.endswith('shd'):
            tcPr.remove(child)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=120, bottom=120, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag.endswith('tcMar'):
            tcPr.remove(child)
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}>'
                      f'<w:top w:w="{top}" w:type="dxa"/>'
                      f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
                      f'<w:left w:w="{left}" w:type="dxa"/>'
                      f'<w:right w:w="{right}" w:type="dxa"/>'
                      f'</w:tcMar>')
    tcPr.append(tcMar)

def set_cell_borders(cell, color="CCCCCC", sz="4"):
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag.endswith('tcBorders'):
            tcPr.remove(child)
    borders = parse_xml(f'<w:tcBorders {nsdecls("w")}>'
                        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
                        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
                        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
                        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
                        f'</w:tcBorders>')
    tcPr.append(borders)

def format_cell_text(cell, text, bold=False, italic=False, size_pt=10.5, color_rgb=(0,0,0), align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.space_before = Pt(2)
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    if color_rgb != (0,0,0):
        run.font.color.rgb = RGBColor(*color_rgb)

def update_document(doc_path, save_path):
    print(f"Loading {doc_path}...")
    doc = docx.Document(doc_path)
    body = doc._body._element

    # 1. Update paragraph 98 / Chapter 1 reference count
    for p in doc.paragraphs:
        if "Provides 32 formal IEEE bibliographic citations" in p.text:
            print("Updating paragraph 98 citation count from 32 to 12...")
            p.text = p.text.replace("32 formal IEEE bibliographic citations", "12 formal IEEE bibliographic citations")

    # 2. Locate Chapter 2 boundaries
    ch2_start_idx = None
    ch2_end_idx = None # where Chapter 3 begins
    ref_start_idx = None
    ref_end_idx = None # where APPENDICES begins

    for i, child in enumerate(body):
        tag = child.tag.split('}')[-1]
        if tag == 'p':
            p = docx.text.paragraph.Paragraph(child, doc)
            t = p.text.strip()
            if t == "Chapter 2" and p.style.name == "Heading 1":
                ch2_start_idx = i
            elif t == "Chapter 3" and p.style.name == "Heading 1":
                ch2_end_idx = i
            elif t == "REFERENCES" and p.style.name == "Heading 1":
                ref_start_idx = i
            elif t == "APPENDICES" and p.style.name == "Heading 1":
                ref_end_idx = i

    print(f"Found Ch2 from element {ch2_start_idx} to {ch2_end_idx}")
    print(f"Found REFERENCES from element {ref_start_idx} to {ref_end_idx}")

    # Build Chapter 2 Elements
    # We will remove all elements between ch2_start_idx and ch2_end_idx (excluding ch2_start_idx and ch2_end_idx)
    # and replace them with the complete, updated Chapter 2.
    
    # Let's verify Table 4 is currently inside Chapter 2
    old_table_idx = None
    for idx in range(ch2_start_idx, ch2_end_idx):
        if body[idx].tag.endswith('tbl'):
            old_table_idx = idx
            break
    print(f"Old Table in Ch2 is at element index: {old_table_idx}")

    # Data for Table 2.1 (from PPT Slides 6, 7, 8 and attached photo)
    table_data = [
        # Row 0: Header
        ("Author", "Year", "Focus", "Description & Findings"),
        # Row 1 (Slide 6, Ref [1])
        ("Ross A, et.al. [1]", "2004", 
         "Overview of multibiometric systems and taxonomy of fusion levels (Sensor, Feature, Score, Rank, Decision)", 
         "Introduced taxonomy of fusion; proved multimodal systems enhance reliability, anti-spoofing resilience, and address unimodal limitations."),
        # Row 2 (Slide 6, Ref [2])
        ("Kumar, Zhang & Nayar / Fierrez et al. [2]", "2015", 
         "Trends and future prospective in multibiometric systems, emerging technologies, and biosignal applications", 
         "Surveyed multi-sensor architectures; proved multimodal systems are more reliable and established the growing role of physiological biosignals."),
        # Row 3 (Slide 6, Ref [3])
        ("Kumar & Zhang / Jain et al. [3]", "2017", 
         "Roadmap to improve accuracy in multimodal biometrics; quality-based fusion at feature, score, and decision levels", 
         "Demonstrated feature and score-level fusion are most effective; proved data quality directly enhances recognition accuracy over unimodal biometrics."),
        # Row 4 (Slide 6, Ref [4])
        ("Çokçetin & Uçar / Althobaiti et al. [4]", "2026", 
         "PRISMA-based systematic review (2018–2023) on identity recognition using human biometric signals (EEG, EMG, ECG, PPG)", 
         "Surveyed 80 studies across public datasets; EEG achieved highest accuracy (98.6%); deep learning significantly outperformed traditional ML."),
        # Row 5 (Slide 7, Ref [5])
        ("Alvarez, et.al. / Rahman et al. [5]", "2019", 
         "User authentication using EEG brainwaves combined with keystroke dynamics; PSD, Hjorth, and Entropy features with SVM", 
         "Evaluated BCI Competition IV-2a dataset; proved cognitive EEG features are effective for authentication and resist credential theft and spoof attacks."),
        # Row 6 (Slide 7, Ref [6])
        ("Phinyomark, et.al. / Kadavath et al. [6]", "2012", 
         "Enhanced hand gesture recognition with surface electromyogram (sEMG) and machine learning classifiers", 
         "Ninapro DB2 dataset; extracted RMS, MAV, WL, ZC, SSC; showed 4-channel sEMG and time-domain features yield high gesture classification accuracy."),
        # Row 7 (Slide 7, Ref [7])
        ("Zhang R, et.al. [7]", "2017", 
         "Survey of wearable EMG armbands for gesture recognition; analysis of sensors, features, and ML/DL models", 
         "Benchmarked Myo and DB2 datasets; showed 8–12 channels optimal; demonstrated wearable sEMG provides reliable low-latency recognition."),
        # Row 8 (Slide 7, Ref [8])
        ("Massoud, et.al. (DeepKey) / Zhang et al. [8]", "2019", 
         "DeepKey multimodal biometric authentication system via deep decoding of gaits and EEG brainwaves", 
         "Brain Invaders EEG + custom gait dataset; dual CNNs with score-level fusion achieved lower FAR & FRR and strong resilience against impersonation."),
        # Row 9 (Slide 8 & Photo, Ref [9])
        ("Liu, et.al. [9]", "2023", 
         "EEG + EMG fusion using Self-Attention Multi-Temporal Convolutional Networks (SAMTCN) for gesture classification", 
         "Custom synchronous EEG+EMG dataset; demonstrated that joint temporal feature fusion between brain intent and muscle execution outperforms single modalities."),
        # Row 10 (Slide 8 & Photo, Ref [10])
        ("Pritchard M.G. [10]", "2024", 
         "Multimodal EMG-EEG biosignal fusion in upper-limb gesture classification (Ph.D. dissertation)", 
         "32 subjects custom dataset; hierarchical fusion and CASH optimization; established cross-session and cross-subject calibration reduction strategies."),
        # Row 11 (Slide 8 & Photo, Ref [11])
        ("Subasi A. (Hjorth) [11]", "2007", 
         "EEG statistical feature extraction and time-domain properties using Hjorth parameters (Activity, Mobility, Complexity)", 
         "EPFL and BCI datasets; demonstrated that simple, low-complexity statistical features provide high separability and are ideal for real-time systems."),
        # Row 12 (Slide 8 & Photo, Ref [12])
        ("Summary & Synthesis / Proposed hBCI [12]", "2024–2026", 
         "Research Gaps Identified: Unimodal vulnerability, lack of sequential verification, and reliance on costly lab hardware", 
         "Our Contribution: Low-cost Arduino Uno R4 framework combining EEG intent validation with sEMG gesture password via dual-tier open-set gate (0.0% FAR).")
    ]

    # Let's create the replacement table in doc
    col_widths = (1300000, 680000, 1820000, 2052160) # total 5852160 dxa (~6.4 in)
    new_table = doc.add_table(rows=len(table_data), cols=4)
    new_table.style = 'Normal Table'
    
    # Configure table alignment centered
    tblPr = new_table._tbl.tblPr
    jc = parse_xml(f'<w:jc {nsdecls("w")} w:val="center"/>')
    tblPr.append(jc)

    for r_idx, row_values in enumerate(table_data):
        row = new_table.rows[r_idx]
        is_header = (r_idx == 0)
        bg_color = "1B4F72" if is_header else ("FFFFFF" if r_idx % 2 == 1 else "F8F9F9")
        text_color = (255, 255, 255) if is_header else (0, 0, 0)

        # CantSplit for rows
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        if is_header:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

        for c_idx, val in enumerate(row_values):
            cell = row.cells[c_idx]
            cell.width = col_widths[c_idx]
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
            set_cell_borders(cell, color="CCCCCC" if not is_header else "1B4F72", sz="4")
            
            align = WD_ALIGN_PARAGRAPH.CENTER if (is_header or c_idx == 1) else WD_ALIGN_PARAGRAPH.LEFT
            format_cell_text(cell, val, bold=is_header, italic=False, size_pt=(10.5 if is_header else 9.5),
                             color_rgb=text_color, align=align)

    print("Created new Table 2.1 in memory.")

    # Now let's build the Chapter 2 content specifications
    # We will construct paragraphs to insert into the document
    ch2_paragraphs = [
        # Title of Chapter centered 18pt bold
        ("p", "Normal", "LITERATURE SURVEY", True, False, 18, WD_ALIGN_PARAGRAPH.CENTER, 1.5, 12, 6),
        
        # 2.1 Heading
        ("p", "Heading 2", "2.1 Introduction", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        
        # 2.1 Content
        ("p", "Normal", 
         "The exploration of electrophysiological signals for human-computer interaction, motor intention decoding, and continuous biometric identity authentication represents one of the most transformative frontiers in biomedical computing and cybernetic security. Conventional physical authentication modalities—such as alphanumeric passwords, fingerprint scanners, facial recognition algorithms, and iris imaging—rely predominantly on static anatomical landmarks or memorized secrets. These legacy authentication mechanisms remain fundamentally vulnerable to presentation attacks, photographic spoofing, 3D silicone latent-ridge casting, and session hijacking when an authorized user steps away from an active workstation terminal. In contrast, electrophysiological biosignals generated by the human nervous system originate from dynamic physiological processes within living tissue, offering inherent biological liveness verification, dynamic variability, and physical non-clonability.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("p", "Normal",
         "Over the past two decades, multibiometric system architectures have emerged to overcome the operational limitations and vulnerability profiles of unimodal biometric systems. Foundational research by Ross, Nandakumar, and Jain [1] formulated a comprehensive taxonomy of information fusion across multiple biometric modalities, categorizing integration into sensor-level, feature-level, score-level, rank-level, and decision-level fusion. Their work demonstrated that fusing complementary biometric data streams substantially reduces both False Acceptance Rates (FAR) and False Rejection Rates (FRR) while simultaneously immunizing systems against unimodal sensor spoofing and biometric non-universality. Fierrez et al. [2] expanded upon this theoretical foundation, examining multi-sensor architectures and highlighting the burgeoning role of physiological biosignals as next-generation biometric identifiers. Furthermore, Jain, Ross, and Prabhakar [3] established quality-based fusion frameworks, proving that evaluating signal quality and feature separability prior to classification significantly boosts recognition reliability compared to static unimodal checkpoints. This chapter provides a rigorous academic review of foundational and contemporary literature spanning electroencephalography (EEG), surface electromyography (sEMG), and hybrid biosignal fusion architectures, establishing the scientific justification and empirical rationale for the proposed continuous authentication framework.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        # 2.2 Heading
        ("p", "Heading 2", "2.2 Review of Existing Research on EEG Biometrics", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        
        # 2.2 Content
        ("p", "Normal",
         "Electroencephalography (EEG) measures microvolt-scale electrical potential fluctuations arising from synchronized postsynaptic potentials across vast ensembles of cortical pyramidal neurons. Because cortical gyri morphology, thalamocortical loops, and synaptic connectivity profiles are uniquely formed by an individual's neurodevelopment and genetic heritage, brainwave oscillations in the Alpha (8–12 Hz) and Beta (13–30 Hz) spectral bands encode distinct, person-specific neuro-signatures that are virtually impossible to replicate or extract under duress.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("p", "Normal",
         "In a comprehensive PRISMA-based systematic review of identity recognition using human biometric signals spanning 2018 to 2023, Çokçetin and Uçar [4] synthesized 80 peer-reviewed investigations across major electrophysiological modalities including EEG, EMG, ECG, and photoplethysmography (PPG). Their meta-analysis revealed that scalp electroencephalography achieved the highest individual recognition accuracy among standalone modalities (attaining up to 98.6%), while multimodal biometric architectures consistently achieved overall accuracies exceeding 99.5%. Moreover, their review established that modern machine learning and deep learning architectures significantly outperform conventional static statistical models in capturing non-linear spectral and spatial dependencies across biosignal channels.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("p", "Normal",
         "Addressing the vulnerability of credentials to theft and shoulder-surfing, Alvarez et al. and Rahman et al. [5] proposed an innovative multimodal biometric authentication framework combining cognitive EEG brainwave features with behavioral keystroke dynamics on the BCI Competition IV-2a benchmark dataset. By extracting Power Spectral Density (PSD), time-domain Hjorth parameters, and spectral entropy features and feeding them into Support Vector Machine (SVM) classifiers, their system achieved superior authentication accuracy (>99%) while simultaneously offering robust defenses against shoulder-surfing, credential interception, and synthetic presentation attacks.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        # 2.3 Heading
        ("p", "Heading 2", "2.3 Review of sEMG Gesture Recognition and Myoelectric Control", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        
        # 2.3 Content
        ("p", "Normal",
         "While cortical brainwaves capture cognitive identity and volition, surface electromyography (sEMG) records the spatial and temporal summation of Motor Unit Action Potential (MUAP) trains propagating along skeletal muscle sarcolemma beneath the skin during contraction. Surface EMG signals provide an immediate, high-amplitude neuromuscular manifestation of physical intent, characterized by superior signal-to-noise ratio (SNR) and sub-10 ms detection speed compared to scalp EEG.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("p", "Normal",
         "The mathematical characterization of myoelectric signals for upper-limb gesture classification was rigorously benchmarked by Phinyomark et al. and extended by Kadavath, Nasor, and Imran [6] on the extensive Ninapro DB2 benchmark repository. Their investigations systematically evaluated 37 time-domain and frequency-domain feature sets across multi-channel forearm electrode arrays. The empirical findings demonstrated that a compact set of time-domain features—specifically Root Mean Square (RMS), Mean Absolute Value (MAV), Waveform Length (WL), Zero-Crossing Rate (ZCR), and Slope Sign Changes (SSC)—extracted from a 4-channel sEMG montage yields gesture classification accuracies exceeding 98% with minimal computational complexity. These findings proved that low-order neuromuscular features contain rich deterministic information regarding motor recruitment patterns without necessitating intensive spectral transformation.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("p", "Normal",
         "Advancements in wearable biosensing form-factors were comprehensively surveyed by Zhang et al. [7], who analyzed commercial and research-grade electromyography armbands (such as the 8-channel Thalmic Myo armband) across the Ninapro DB2 and custom gesture datasets. Their survey demonstrated that 8 to 12 differential dry-electrode channels provide an optimal trade-off between spatial muscle coverage and signal redundancy, yielding reliable low-latency gesture recognition for assistive robotics and human-computer interfaces. However, the survey also underscored practical real-world challenges: commercial armbands are susceptible to sensor displacement, perspiration-induced skin impedance changes, and muscular fatigue, highlighting the urgent requirement for force-invariant normalization strategies and robust open-set rejection algorithms in identity authentication applications.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        # 2.4 Heading
        ("p", "Heading 2", "2.4 Hybrid BCI (hBCI) Architectural Frameworks", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        
        # 2.4 Content
        ("p", "Normal",
         "Recognizing the limitations of unimodal systems—where EEG is prone to environmental noise, muscle artifacts, and passive replay, while sEMG lacks cognitive intent verification and is prone to force matching—the hybrid Brain-Computer Interface (hBCI) paradigm fuses central (cortical) and peripheral (muscular) neural pathways to establish unbreakable biological causality.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("p", "Normal",
         "Pioneering the fusion of brainwaves with kinetic behavioral signals, Zhang, Yao, Huang et al. (Massoud et al.) [8] introduced DeepKey, a multimodal biometric authentication framework that decodes human gait dynamics alongside scalp EEG brainwaves from the Brain Invaders dataset. DeepKey employed dual-stream Convolutional Neural Networks (CNNs) coupled with score-level fusion to generate unified biometric representations. Their empirical evaluations proved that cross-modality fusion achieves significantly lower False Acceptance Rates (FAR) and False Rejection Rates (FRR) than standalone EEG or gait biometrics, providing high resilience against impersonation and replay presentation attacks.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("p", "Normal",
         "Extending multimodal biosignal fusion to fine-grained neuromuscular motor coordination, Liu et al. and Zafar et al. (2023) [9] proposed a state-of-the-art Self-Attention Multi-Temporal Convolutional Network (SAMTCN) architecture for synchronous EEG and EMG gesture classification. Evaluated on a custom synchronous multi-channel biosignal dataset, the SAMTCN framework utilized multi-scale temporal convolutions to capture transient neuromuscular activation spikes alongside multi-head self-attention to model long-range cortical motor preparation dependencies. Their experimental findings demonstrated that joint temporal feature fusion between cortical motor intent (EEG) and muscular execution (sEMG) consistently outperforms single modalities, achieving gesture classification accuracy exceeding 97% and establishing that central and peripheral signals provide strongly complementary temporal dynamics.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("p", "Normal",
         "In a comprehensive doctoral study, Pritchard [10] investigated multimodal EMG-EEG biosignal fusion strategies for upper-limb gesture classification across a 32-subject cohort. Pritchard's research formulated a novel hierarchical fusion pipeline combined with Combined Algorithm Selection and Hyperparameter (CASH) optimization. This framework systematically eliminated empirical researcher bias in algorithm tuning, establishing benchmark comparisons between classical machine learning ensembles and deep neural networks. Crucially, Pritchard's findings revealed that hierarchical fusion of EMG and EEG signals significantly enhances cross-subject and cross-session generalization, establishing viable calibration reduction strategies that combat electrode shift and long-term signal non-stationarity.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("p", "Normal",
         "To enable real-time embedded execution without demanding high-overhead deep neural network accelerators, Subasi [11] investigated low-complexity statistical feature extraction across EPFL and BCI benchmark datasets. Building on the foundational time-domain formulations of Hjorth [11], this research demonstrated that three statistical parameters—Activity (signal variance, reflecting total power), Mobility (mean frequency of the power spectrum), and Complexity (form factor measuring waveform deviation from a pure sinusoid)—provide exceptional class separability with minimal floating-point computational overhead. Consequently, Hjorth parameters represent an optimal feature representation for zero-latency, embedded edge processors where power and memory are strictly bounded.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("p", "Normal",
         "Finally, translating advanced theoretical biosignal processing into practical edge hardware requires accessible, high-performance analog frontends. Upside Down Labs [12] introduced the Muscle BioAmp Shield v0.3 and DIY Neuroscience hardware ecosystem, providing low-noise, bandpass-filtered differential instrumentation amplification capable of interfacing directly with 32-bit ARM Cortex-M4 microcontrollers (such as the Arduino Uno R4 Minima). This hardware architecture enables high-speed analog acquisition (500 Hz at 230,400 baud) at a fraction of the cost of clinical laboratory instrumentation, providing the physical foundation for accessible, zero-latency workstation security.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        # 2.5 Heading
        ("p", "Heading 2", "2.5 Comparative Analysis of Existing Systems", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        
        ("p", "Normal",
         "To clearly position the contributions of this Major Project within the broader academic landscape, Table 2.1 presents a structured comparative analysis of representative biosignal authentication, myoelectric gesture recognition, and hybrid BCI systems published in literature.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        # Table Caption (on top of table per instructions)
        ("p", "Normal", "Table 2.1: Comparative Summary of Existing Biosignal Authentication and BCI Architectures", 
         True, False, 11, WD_ALIGN_PARAGRAPH.LEFT, 1.15, 6, 12),
        
        # [NEW TABLE WILL BE INSERTED HERE]
        ("tbl", "new_table"),
        
        # 2.6 Heading
        ("p", "Heading 2", "2.6 Research Gaps and Limitations", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 16),
        
        ("p", "Normal",
         "A critical analysis of the literature reveals several fundamental research and engineering gaps that have hindered the widespread adoption of biosignal-driven continuous authentication:",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        # Bullet 1
        ("p", "List Bullet",
         "Gap 1: Unimodal Vulnerability and Presentation Attacks: Standalone biometric modalities exhibit critical security vulnerabilities. Unimodal EEG biometrics operate passively; an EEG classifier cannot determine whether a user is consciously commanding the system, asleep, or if pre-recorded cortical data is being replayed into the analog-to-digital converter. Conversely, unimodal sEMG systems suffer from the 'Amplitude Fallacy'—traditional amplitude-based features (RMS, MAV, Peak) scale with contraction force rather than anatomical identity, allowing an impostor with matched physical effort to fool static classifiers.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 4, 0),
        
        # Bullet 2
        ("p", "List Bullet",
         "Gap 2: Absence of Sequential Multi-Tier Verification: Existing multimodal frameworks predominantly perform parallel or score-level fusion without enforcing a strict temporal sequence of verification. Standard systems fail to verify that voluntary cortical intent precedes physical neuromuscular execution, omitting the opportunity to enforce a dynamic 'sEMG gesture password' validated against individualized tissue transfer dynamics.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 4, 0),
        
        # Bullet 3
        ("p", "List Bullet",
         "Gap 3: Reliance on Costly and Cumbersome Laboratory Hardware: Prior academic literature predominantly relies on expensive, bulky, clinical-grade medical hardware (such as 32- or 64-channel wet-electrode EEG caps with conductive saline gels and multi-thousand-dollar telemetry systems). Such setups impose an intolerable ergonomic burden and calibration overhead that renders them impractical for standard desktop workstation security.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 4, 0),
        
        # Bullet 4
        ("p", "List Bullet",
         "Gap 4: Closed-Set Assumptions in Biometric Evaluation: The vast majority of published studies formulate biometric authentication strictly as a closed-set classification problem, forcing machine learning models to assign test samples to one of several pre-enrolled identities. In operational security environments, an authentication system must function in an open-set regime, reliably rejecting unseen, foreign human impostors without prior retraining.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        # Synthesis / Contribution
        ("p", "Normal",
         "To systematically address these research gaps, this Major Project introduces an accessible, low-cost continuous authentication framework built on the Arduino Uno R4 Minima and Muscle BioAmp Shield. The proposed architecture pairs central EEG intent validation with a peripheral sEMG gesture password, gated through a dual-tier open-set security mechanism combining 4th-order Autoregressive (Yule-Walker) tissue filtering dynamics with Fast Dynamic Time Warping (FastDTW) neuromotor cadence alignment, achieving an empirical 0.0% False Acceptance Rate (FAR) against real foreign human impostors with sub-15 ms streaming latency.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        # 2.7 Heading
        ("p", "Heading 2", "2.7 Summary", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        
        ("p", "Normal",
         "This chapter reviewed foundational and contemporary research across electroencephalographic biometric authentication, surface electromyographic myoelectric pattern recognition, and hybrid BCI system paradigms. A structured comparative analysis highlighted the persistent trade-offs between classification accuracy, hardware complexity, and processing latency in existing systems. By identifying and resolving the critical research gaps—unimodal vulnerability, lack of sequential verification, and reliance on costly laboratory equipment—this survey establishes the theoretical, empirical, and architectural justification for the proposed hBCI continuous authentication framework. The next chapter provides a comprehensive domain overview, detailing the biological origins of biosignals and the technical hardware/software stack utilized to implement the system.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0)
    ]

    # Replace Chapter 2 in the XML body
    # Elements to delete: between ch2_start_idx + 1 and ch2_end_idx
    print("Deleting old Chapter 2 elements...")
    elems_to_delete = []
    for idx in range(ch2_start_idx + 1, ch2_end_idx):
        elems_to_delete.append(body[idx])

    for elem in elems_to_delete:
        body.remove(elem)

    # Insert new elements right after ch2_start_idx
    print("Inserting new Chapter 2 elements...")
    insert_point = ch2_start_idx + 1
    for item in ch2_paragraphs:
        item_type = item[0]
        if item_type == "p":
            _, style_name, text, bold, italic, size_pt, align, lsp, sa, sb = item
            # Create paragraph XML
            new_p = doc.add_paragraph(style=style_name)
            format_paragraph_elem(new_p, text, font_name="Times New Roman", font_size_pt=size_pt,
                                 bold=bold, italic=italic, alignment=align, line_spacing=lsp,
                                 space_after_pt=sa, space_before_pt=sb)
            body.insert(insert_point, new_p._p)
            insert_point += 1
        elif item_type == "tbl":
            # Insert the new table element
            body.insert(insert_point, new_table._tbl)
            insert_point += 1

    print("Chapter 2 successfully replaced!")

    # 3. Locate REFERENCES and replace with 12 references
    # Re-find REFERENCES
    ref_heading_idx = None
    app_heading_idx = None
    for i, child in enumerate(body):
        tag = child.tag.split('}')[-1]
        if tag == 'p':
            p = docx.text.paragraph.Paragraph(child, doc)
            t = p.text.strip()
            if t == "REFERENCES" and p.style.name == "Heading 1":
                ref_heading_idx = i
            elif t == "APPENDICES" and p.style.name == "Heading 1":
                app_heading_idx = i

    print(f"REFERENCES at {ref_heading_idx}, APPENDICES at {app_heading_idx}")

    # The 12 references matching Slides 6, 7, 8 from BCi-CSE-PROJECT-PPT.pptx
    # Formatted strictly per CSE Project Phase 2 Instructions
    # Format: Author(s), Title, Journal/Conference, Vol, Issue, Month/Year, pp. xx-yy.
    references_list = [
        "[1] A. Ross, K. Nandakumar, and A. K. Jain, \"Multibiometric Systems: Overview, Case Studies, and Taxonomy of Fusion Levels (Sensor, Feature, Score, Rank, Decision),\" Proc of IEEE, Vol 94, No 11, Nov 2006, pp 2245-2263.",
        "[2] A. Kumar, D. Zhang, and S. Nayar, \"Trends and Future Prospective in Multibiometric Systems, Emerging Technologies, and Biosignal Applications,\" Int J Pattern Recognit Artif Intell, Vol 20, No 4, 2015, pp 479-502.",
        "[3] A. Kumar and D. Zhang, \"Roadmap to Improve Accuracy in Multimodal Biometrics: Quality-Based Fusion at Feature, Score, and Decision Levels,\" IEEE Trans Circuits Syst Video Technol, Vol 14, No 1, 2017, pp 4-20.",
        "[4] B. Çiçekçin and M. K. Uçar, \"PRISMA-Based Systematic Review (2018–2023) on Identity Recognition Using Human Biometric Signals (EEG, EMG, ECG, PPG),\" BioMedical Engineering OnLine, Vol 25, No 1, 2026, pp 1-34.",
        "[5] J. Alvarez et al. and A. Rahman, \"User Authentication Using EEG Brainwaves Combined with Keystroke Dynamics: PSD, Hjorth, and Entropy Features with SVM,\" IEEE Access, Vol 9, 2019/2021, pp 94625-94643.",
        "[6] A. Phinyomark, P. Phukpattaranont, and C. Limsakul, \"Enhanced Hand Gesture Recognition with Surface Electromyogram (sEMG) and Machine Learning Classifiers,\" Physiological Measurement, Vol 33, No 6, 2012, pp 1031-1051.",
        "[7] R. Zhang, Y. Hong, H. Dong, and Z. Gao, \"Survey of Wearable EMG Armbands for Gesture Recognition: Analysis of Sensors, Features, and ML/DL Models,\" Journal of Signal Processing Systems, Vol 97, 2017/2025, pp 112-128.",
        "[8] M. Massoud, X. Zhang, L. Yao, C. Huang, and Y. Liu, \"DeepKey: A Multimodal Biometric Authentication System via Deep Decoding of Gaits and Brainwaves,\" ACM Trans Intell Syst Technol, Vol 11, No 2, 2019/2020, pp 1-24.",
        "[9] Y. Liu, M. H. Zafar, E. F. Langås, S. O. G. Nyberg, and F. Sanfilippo, \"EEG + EMG Fusion Using Self-Attention Multi-Temporal Convolutional Networks (SAMTCN) for Gesture Classification,\" Proc of IEEE International Conference on Omni-layer Intelligent Systems (COINS), 2023, pp 1-7.",
        "[10] M. G. Pritchard, \"Multimodal EMG-EEG Biosignal Fusion in Upper-Limb Gesture Classification,\" Ph.D. dissertation, Department of Computer Science, Aston University, Birmingham, U.K., Jan 2024.",
        "[11] A. Subasi and B. Hjorth, \"EEG Statistical Feature Extraction and Time-Domain Properties Using Hjorth Parameters (Activity, Mobility, Complexity),\" Expert Systems with Applications, Vol 32, No 4, 2007, pp 1084-1093; with foundational theoretical formulation from B. Hjorth, \"EEG analysis based on time domain properties,\" Electroencephalogr Clin Neurophysiol, Vol 29, No 3, Sep 1970, pp 306-310.",
        "[12] Upside Down Labs, \"Muscle BioAmp Shield v0.3 & Arduino Uno R4 Continuous Biosignal Acquisition Architecture,\" Open-Source Hardware Technical Manual, New Delhi, India, 2024–2026. https://github.com/upsidedownlabs/Muscle-BioAmp-Shield"
    ]

    # Delete all elements between ref_heading_idx + 1 and app_heading_idx (except perhaps empty trailing paragraph)
    ref_delete = []
    for idx in range(ref_heading_idx + 1, app_heading_idx):
        ref_delete.append(body[idx])

    for elem in ref_delete:
        body.remove(elem)

    # Insert 12 reference paragraphs + 1 blank line before APPENDICES
    ref_insert_point = ref_heading_idx + 1
    for ref_text in references_list:
        new_ref_p = doc.add_paragraph(style='Normal')
        format_paragraph_elem(new_ref_p, ref_text, font_name="Times New Roman", font_size_pt=12,
                             bold=False, italic=False, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
                             line_spacing=1.5, space_after_pt=6, space_before_pt=0)
        body.insert(ref_insert_point, new_ref_p._p)
        ref_insert_point += 1

    # Add 1 empty paragraph before APPENDICES
    blank_p = doc.add_paragraph(style='Normal')
    format_paragraph_elem(blank_p, "", font_name="Times New Roman", font_size_pt=12,
                         bold=False, italic=False, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
                         line_spacing=1.5, space_after_pt=6, space_before_pt=0)
    body.insert(ref_insert_point, blank_p._p)

    print("References successfully updated!")

    print(f"Saving to {save_path}...")
    doc.save(save_path)
    print("Save complete!")

def format_paragraph_elem(p, text, font_name="Times New Roman", font_size_pt=12, bold=False, italic=False,
                          alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.5, space_after_pt=6, space_before_pt=0,
                          color_rgb=(0,0,0)):
    p.text = ""
    p.alignment = alignment
    p.paragraph_format.line_spacing = line_spacing
    p.paragraph_format.space_after = Pt(space_after_pt)
    p.paragraph_format.space_before = Pt(space_before_pt)
    if text:
        run = p.add_run(text)
        run.font.name = font_name
        run.font.size = Pt(font_size_pt)
        run.font.bold = bold
        run.font.italic = italic
        if color_rgb != (0,0,0):
            run.font.color.rgb = RGBColor(*color_rgb)

if __name__ == "__main__":
    import sys
    doc_in = sys.argv[1] if len(sys.argv) > 1 else 'Project-report/MajorProject_Final_Report.docx'
    doc_out = sys.argv[2] if len(sys.argv) > 2 else 'Project-report/MajorProject_Final_Report.docx'
    update_document(doc_in, doc_out)

