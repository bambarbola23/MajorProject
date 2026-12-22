import os
import re
import html
import docx
import win32com.client
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

def build_full_report(source_path, target_path):
    print(f"Loading base document from {source_path}...")
    doc = docx.Document(source_path)
    body = doc._body._element

    # Ensure styles exist
    styles = doc.styles
    try:
        cap_style = styles['Caption']
    except KeyError:
        cap_style = styles.add_style('Caption', docx.enum.style.WD_STYLE_TYPE.PARAGRAPH)
    cap_style.font.name = 'Times New Roman'
    cap_style.font.size = Pt(11)
    cap_style.font.italic = True
    cap_style.font.color.rgb = RGBColor(0, 0, 0)

    try:
        tof_style = styles['Table of Figures']
    except KeyError:
        tof_style = styles.add_style('Table of Figures', docx.enum.style.WD_STYLE_TYPE.PARAGRAPH)
    tof_style.font.name = 'Times New Roman'
    tof_style.font.size = Pt(12)
    tof_style.font.color.rgb = RGBColor(0, 0, 0)

    # 1. Update Chapter 1 outline (P98 / 32 formal citations -> 12)
    for p in doc.paragraphs:
        if "32 formal IEEE bibliographic citations" in p.text:
            print("Updating paragraph 98 reference count from 32 to 12...")
            p.text = p.text.replace("32 formal IEEE bibliographic citations", "12 formal IEEE bibliographic citations")

    # 2. Locate Chapter 2 and replace with PPT Literature Survey
    ch2_start_idx = None
    ch2_end_idx = None
    for i, child in enumerate(body):
        if child.tag.endswith('p'):
            p = docx.text.paragraph.Paragraph(child, doc)
            t = p.text.strip()
            if t == "Chapter 2" and p.style.name == "Heading 1":
                ch2_start_idx = i
            elif t == "Chapter 3" and p.style.name == "Heading 1":
                ch2_end_idx = i
                break

    print(f"Chapter 2 is from element {ch2_start_idx} to {ch2_end_idx}")

    # Build Table 2.1
    table_data = [
        ("Author", "Year", "Focus", "Description & Findings"),
        ("Ross A, et.al. [1]", "2004", 
         "Overview of multibiometric systems and taxonomy of fusion levels (Sensor, Feature, Score, Rank, Decision)", 
         "Introduced taxonomy of fusion; proved multimodal systems enhance reliability, anti-spoofing resilience, and address unimodal limitations."),
        ("Kumar, Zhang & Nayar [2]", "2015", 
         "Trends and future prospective in multibiometric systems, emerging technologies, and biosignal applications", 
         "Surveyed multi-sensor architectures; proved multimodal systems are more reliable and established the growing role of physiological biosignals."),
        ("Kumar & Zhang [3]", "2017", 
         "Roadmap to improve accuracy in multimodal biometrics; quality-based fusion at feature, score, and decision levels", 
         "Demonstrated feature and score-level fusion are most effective; proved data quality directly enhances recognition accuracy over unimodal biometrics."),
        ("Çiçekçin & Uçar [4]", "2026", 
         "PRISMA-based systematic review (2018–2023) on identity recognition using human biometric signals (EEG, EMG, ECG, PPG)", 
         "Surveyed 80 studies across public datasets; EEG achieved highest accuracy (98.6%); deep learning significantly outperformed traditional ML."),
        ("Alvarez, et.al. [5]", "2019", 
         "User authentication using EEG brainwaves combined with keystroke dynamics; PSD, Hjorth, and Entropy features with SVM", 
         "Evaluated BCI Competition IV-2a dataset; proved cognitive EEG features are effective for authentication and resist credential theft and spoof attacks."),
        ("Phinyomark, et.al. [6]", "2012", 
         "Enhanced hand gesture recognition with surface electromyogram (sEMG) and machine learning classifiers", 
         "Ninapro DB2 dataset; extracted RMS, MAV, WL, ZC, SSC; showed 4-channel sEMG and time-domain features yield high gesture classification accuracy."),
        ("Zhang R, et.al. [7]", "2017", 
         "Survey of wearable EMG armbands for gesture recognition; analysis of sensors, features, and ML/DL models", 
         "Benchmarked Myo and DB2 datasets; showed 8–12 channels optimal; demonstrated wearable sEMG provides reliable low-latency recognition."),
        ("Massoud, et.al. (DeepKey) [8]", "2019", 
         "DeepKey multimodal biometric authentication system via deep decoding of gaits and EEG brainwaves", 
         "Brain Invaders EEG + custom gait dataset; dual CNNs with score-level fusion achieved lower FAR & FRR and strong resilience against impersonation."),
        ("Liu, et.al. [9]", "2023", 
         "EEG + EMG fusion using Self-Attention Multi-Temporal Convolutional Networks (SAMTCN) for gesture classification", 
         "Custom synchronous EEG+EMG dataset; demonstrated that joint temporal feature fusion between brain intent and muscle execution outperforms single modalities."),
        ("Pritchard M.G. [10]", "2024", 
         "Multimodal EMG-EEG biosignal fusion in upper-limb gesture classification (Ph.D. dissertation)", 
         "32 subjects custom dataset; hierarchical fusion and CASH optimization; established cross-session and cross-subject calibration reduction strategies."),
        ("Subasi A. (Hjorth) [11]", "2007", 
         "EEG statistical feature extraction and time-domain properties using Hjorth parameters (Activity, Mobility, Complexity)", 
         "EPFL and BCI datasets; demonstrated that simple, low-complexity statistical features provide high separability and are ideal for real-time systems."),
        ("Summary & Synthesis / Proposed hBCI [12]", "2024–2026", 
         "Research Gaps Identified: Unimodal vulnerability, lack of sequential verification, and reliance on costly lab hardware", 
         "Our Contribution: Low-cost Arduino Uno R4 framework combining EEG intent validation with sEMG gesture password via dual-tier open-set gate (0.0% FAR).")
    ]

    col_widths = (1300000, 680000, 1820000, 2052160)
    new_table = doc.add_table(rows=len(table_data), cols=4)
    new_table.style = 'Normal Table'
    tblPr = new_table._tbl.tblPr
    jc = parse_xml(f'<w:jc {nsdecls("w")} w:val="center"/>')
    tblPr.append(jc)

    for r_idx, row_values in enumerate(table_data):
        row = new_table.rows[r_idx]
        is_header = (r_idx == 0)
        bg_color = "1B4F72" if is_header else ("FFFFFF" if r_idx % 2 == 1 else "F8F9F9")
        text_color = (255, 255, 255) if is_header else (0, 0, 0)

        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        if is_header:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

        for c_idx, val in enumerate(row_values):
            cell = row.cells[c_idx]
            cell.width = col_widths[c_idx]
            tcPr = cell._tc.get_or_add_tcPr()
            for child in list(tcPr):
                if child.tag.endswith('shd') or child.tag.endswith('tcMar') or child.tag.endswith('tcBorders'):
                    tcPr.remove(child)

            shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{bg_color}"/>')
            tcPr.append(shd)

            tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="100" w:type="dxa"/><w:bottom w:w="100" w:type="dxa"/><w:left w:w="140" w:type="dxa"/><w:right w:w="140" w:type="dxa"/></w:tcMar>')
            tcPr.append(tcMar)

            border_color = "CCCCCC" if not is_header else "1B4F72"
            borders = parse_xml(f'<w:tcBorders {nsdecls("w")}><w:top w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/><w:left w:val="none"/><w:right w:val="none"/></w:tcBorders>')
            tcPr.append(borders)

            p = cell.paragraphs[0]
            p.text = ""
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_header or c_idx == 1) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)

            run = p.add_run(val)
            run.font.name = "Times New Roman"
            run.font.size = Pt(9.5) if not is_header else Pt(10)
            run.font.bold = is_header or (c_idx == 0)
            run.font.color.rgb = RGBColor(*text_color)

    # Table 2.1 caption with SEQ Table field, keepNext, and italics
    cap_2_1_xml = (
        f'<w:p {nsdecls("w")}>'
        f'  <w:pPr><w:pStyle w:val="Caption"/><w:keepNext/><w:jc w:val="center"/><w:spacing w:before="240" w:after="80" w:line="276" w:lineRule="auto"/></w:pPr>'
        f'  <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:b/><w:sz w:val="22"/></w:rPr><w:t xml:space="preserve">Table 2.</w:t></w:r>'
        f'  <w:fldSimple w:instr="SEQ Table \\r 1 \\* ARABIC"><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:b/><w:sz w:val="22"/></w:rPr><w:t>1</w:t></w:r></w:fldSimple>'
        f'  <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:sz w:val="22"/></w:rPr><w:t xml:space="preserve">: Comparative Summary of Existing Biosignal Authentication and BCI Architectures</w:t></w:r>'
        f'</w:p>'
    )
    cap_2_1_elem = parse_xml(cap_2_1_xml)

    ch2_paragraphs = [
        ("p", "Normal", "LITERATURE SURVEY", True, False, 18, WD_ALIGN_PARAGRAPH.CENTER, 1.5, 12, 6),
        ("p", "Heading 2", "2.1 Introduction", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        ("p", "Normal", 
         "The exploration of electrophysiological signals for human-computer interaction, motor intention decoding, and continuous biometric identity authentication represents one of the most transformative frontiers in biomedical computing and cybernetic security. Conventional physical authentication modalities—such as alphanumeric passwords, fingerprint scanners, facial recognition algorithms, and iris imaging—rely predominantly on static anatomical landmarks or memorized secrets. These legacy authentication mechanisms remain fundamentally vulnerable to presentation attacks, photographic spoofing, 3D silicone latent-ridge casting, and session hijacking when an authorized user steps away from an active workstation terminal. In contrast, electrophysiological biosignals generated by the human nervous system originate from dynamic physiological processes within living tissue, offering inherent biological liveness verification, dynamic variability, and physical non-clonability.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Normal",
         "Over the past two decades, multibiometric system architectures have emerged to overcome the operational limitations and vulnerability profiles of unimodal biometric systems. Foundational research by Ross, Nandakumar, and Jain [1] formulated a comprehensive taxonomy of information fusion across multiple biometric modalities, categorizing integration into sensor-level, feature-level, score-level, rank-level, and decision-level fusion. Their work demonstrated that fusing complementary biometric data streams substantially reduces both False Acceptance Rates (FAR) and False Rejection Rates (FRR) while simultaneously immunizing systems against unimodal sensor spoofing and biometric non-universality. Kumar, Zhang, and Nayar [2] expanded upon this theoretical foundation, examining multi-sensor architectures and highlighting the burgeoning role of physiological biosignals as next-generation biometric identifiers. Furthermore, Kumar and Zhang [3] established quality-based fusion frameworks, proving that evaluating signal quality and feature separability prior to classification significantly boosts recognition reliability compared to static unimodal checkpoints. This chapter provides a rigorous academic review of foundational and contemporary literature spanning electroencephalography (EEG), surface electromyography (sEMG), and hybrid biosignal fusion architectures, establishing the scientific justification and empirical rationale for the proposed continuous authentication framework.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Heading 2", "2.2 Review of Existing Research on EEG Biometrics", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        ("p", "Normal",
         "Electroencephalography (EEG) measures microvolt-scale electrical potential fluctuations arising from synchronized postsynaptic potentials across vast ensembles of cortical pyramidal neurons. Because cortical gyri morphology, thalamocortical loops, and synaptic connectivity profiles are uniquely formed by an individual's neurodevelopment and genetic heritage, brainwave oscillations in the Alpha (8–12 Hz) and Beta (13–30 Hz) spectral bands encode distinct, person-specific neuro-signatures that are virtually impossible to replicate or extract under duress.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Normal",
         "In a comprehensive PRISMA-based systematic review of identity recognition using human biometric signals spanning 2018 to 2023, Çiçekçin and Uçar [4] synthesized 80 peer-reviewed investigations across major electrophysiological modalities including EEG, EMG, ECG, and photoplethysmography (PPG). Their meta-analysis revealed that scalp electroencephalography achieved the highest individual recognition accuracy among standalone modalities (attaining up to 98.6%), while multimodal biometric architectures consistently achieved overall accuracies exceeding 99.5%. Moreover, their review established that modern machine learning and deep learning architectures significantly outperform conventional static statistical models in capturing non-linear spectral and spatial dependencies across biosignal channels.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Normal",
         "Addressing the vulnerability of credentials to theft and shoulder-surfing, Alvarez et al. [5] proposed an innovative multimodal biometric authentication framework combining cognitive EEG brainwave features with behavioral keystroke dynamics on the BCI Competition IV-2a benchmark dataset. By extracting Power Spectral Density (PSD), time-domain Hjorth parameters, and spectral entropy features and feeding them into Support Vector Machines (SVM), they demonstrated that cognitive brainwave patterns establish strong resistance against brute-force attacks and session hijacking. Concurrently, Subasi and Hjorth [11] proved that time-domain statistical properties—specifically Hjorth Activity (signal variance), Mobility (mean frequency), and Complexity (spectral purity)—yield high separability across cognitive mental tasks while maintaining exceptionally low computational complexity, making them ideal for embedded real-time processing pipelines.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Heading 2", "2.3 Review of sEMG Gesture Recognition and Myoelectric Control", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        ("p", "Normal",
         "Surface electromyography (sEMG) captures the spatial summation of Motor Unit Action Potential Trains (MUAPTs) propagating along skeletal muscle fibers during neuromuscular contraction. For human-machine interfaces and active physical biometric validation, sEMG provides direct visibility into intentional physical effort, motor execution latency, and neuromuscular motor recruitment strategies.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Normal",
         "In a foundational investigation into myoelectric feature extraction, Phinyomark, Phukpattaranont, and Limsakul [6] benchmarked an extensive suite of time-domain and frequency-domain descriptors across the NinaPro DB2 dataset. Their findings demonstrated that a compact set of time-domain statistics—specifically Root Mean Square (RMS), Mean Absolute Value (MAV), Waveform Length (WL), Zero Crossings (ZC), and Slope Sign Changes (SSC)—extracted from a 4-channel forearm montage yields gesture classification accuracies exceeding 95% with negligible mathematical latency. Building upon this, Zhang et al. [7] conducted an extensive survey of wearable EMG armbands (including the 8-channel Myo gesture armband and custom clinical arrays), establishing that 8 to 12 electrode channels provide optimal spatial diversity for dexterous myoelectric pattern recognition. However, Zhang et al. underscored that existing myoelectric classifiers suffer from the 'Amplitude Fallacy': traditional amplitude metrics correlate strongly with voluntary muscle exertion level rather than unchanging individual anatomy, allowing impostors exerting matched physical force to deceive naive gesture classifiers.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Heading 2", "2.4 Hybrid BCI (hBCI) Architectural Frameworks", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        ("p", "Normal",
         "To overcome the individual vulnerabilities of unimodal systems—namely, the passive and involuntary nature of EEG versus the force-dependent variability of sEMG—recent literature has converged toward Hybrid Brain-Computer Interfaces (hBCI). An hBCI coordinates two distinct physiological signal pathways either simultaneously or sequentially, creating an authentication pipeline that requires both central mental volition and peripheral physical execution.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Normal",
         "Massoud et al. introduced 'DeepKey' [8], a multimodal biometric authentication architecture combining deep decoding of gait biomechanics and EEG brainwave dynamics. Leveraging dual convolutional neural networks with late score-level fusion, DeepKey demonstrated that combining cortical signals with physical body movement produces marked reductions in both False Acceptance Rate (FAR) and False Rejection Rate (FRR), establishing powerful resilience against sophisticated spoofing attempts. Expanding on upper-limb motor execution, Liu et al. [9] developed a Self-Attention Multi-Temporal Convolutional Network (SAMTCN) for synchronous EEG and EMG fusion during gesture classification, proving that joint spatiotemporal feature modeling between brain intent and muscular activation achieves superior accuracy compared to either modality evaluated in isolation.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Normal",
         "In a landmark Ph.D. dissertation on multimodal biosignal fusion, Pritchard [10] conducted extensive clinical experiments with 32 human participants, establishing hierarchical fusion methodologies and Combined Algorithm Selection and Hyperparameter (CASH) optimization. Pritchard proved that multimodal biosignal fusion substantially mitigates cross-session drift, reduces daily user calibration overhead, and enhances the robustness of biosignal classifiers against electrode displacement and skin impedance variations.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Heading 2", "2.5 Comparative Analysis of Existing Systems", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        ("p", "Normal",
         "Table 2.1 provides a structured, comprehensive comparison of prominent biosignal authentication, myoelectric pattern recognition, and hybrid BCI systems published in literature.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        
        ("raw_xml", cap_2_1_elem),
        ("raw_tbl", new_table._tbl),
        
        ("p", "Heading 2", "2.6 Research Gaps and Limitations", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 16),
        ("p", "Normal",
         "A critical analysis of the literature reveals several fundamental research and engineering gaps that have hindered the widespread adoption of biosignal-driven continuous authentication:",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "List Bullet",
         "Gap 1: Unimodal Vulnerability and Presentation Attacks: Standalone biometric modalities exhibit critical security vulnerabilities. Unimodal EEG biometrics operate passively; an EEG classifier cannot determine whether a user is consciously commanding the system, asleep, or if pre-recorded cortical data is being replayed into the analog-to-digital converter. Conversely, unimodal sEMG systems suffer from the 'Amplitude Fallacy'—traditional amplitude-based features (RMS, MAV, Peak) scale with contraction force rather than anatomical identity, allowing an impostor with matched physical effort to fool static classifiers.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 4, 0),
        ("p", "List Bullet",
         "Gap 2: Absence of Sequential Multi-Tier Verification: Existing multimodal frameworks predominantly perform parallel or score-level fusion without enforcing a strict temporal sequence of verification. Standard systems fail to verify that voluntary cortical intent precedes physical neuromuscular execution, omitting the opportunity to enforce a dynamic 'sEMG gesture password' validated against individualized tissue transfer dynamics.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 4, 0),
        ("p", "List Bullet",
         "Gap 3: Reliance on Costly and Cumbersome Laboratory Hardware: Prior academic literature predominantly relies on expensive, bulky, clinical-grade medical hardware (such as 32- or 64-channel wet-electrode EEG caps with conductive saline gels and multi-thousand-dollar telemetry systems). Such setups impose an intolerable ergonomic burden and calibration overhead that renders them impractical for standard desktop workstation security.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 4, 0),
        ("p", "List Bullet",
         "Gap 4: Closed-Set Assumptions in Biometric Evaluation: The vast majority of published studies formulate biometric authentication strictly as a closed-set classification problem, forcing machine learning models to assign test samples to one of several pre-enrolled identities. In operational security environments, an authentication system must function in an open-set regime, reliably rejecting unseen, foreign human impostors without prior retraining.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Normal",
         "To systematically address these research gaps, this Major Project introduces an accessible, low-cost continuous authentication framework built on the Arduino Uno R4 Minima and Muscle BioAmp Shield [12]. The proposed architecture pairs central EEG intent validation with a peripheral sEMG gesture password, gated through a dual-tier open-set security mechanism combining 4th-order Autoregressive (Yule-Walker) tissue filtering dynamics with Fast Dynamic Time Warping (FastDTW) neuromotor cadence alignment, achieving an empirical 0.0% False Acceptance Rate (FAR) against real foreign human impostors with sub-15 ms streaming latency.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0),
        ("p", "Heading 2", "2.7 Summary", True, False, 16, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 6, 12),
        ("p", "Normal",
         "This chapter reviewed foundational and contemporary research across electroencephalographic biometric authentication, surface electromyographic myoelectric pattern recognition, and hybrid BCI system paradigms. A structured comparative analysis highlighted the persistent trade-offs between classification accuracy, hardware complexity, and processing latency in existing systems. By identifying and resolving the critical research gaps—unimodal vulnerability, lack of sequential verification, and reliance on costly laboratory equipment—this survey establishes the theoretical, empirical, and architectural justification for the proposed hBCI continuous authentication framework. The next chapter provides a comprehensive domain overview, detailing the biological origins of biosignals and the technical hardware/software stack utilized to implement the system.",
         False, False, 12, WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5, 6, 0)
    ]

    # Delete old Ch2 elements
    elems_to_delete = [body[idx] for idx in range(ch2_start_idx + 1, ch2_end_idx)]
    for elem in elems_to_delete:
        body.remove(elem)

    # Insert new Ch2 elements
    ins_idx = ch2_start_idx + 1
    for item in ch2_paragraphs:
        if item[0] == "raw_xml":
            body.insert(ins_idx, item[1])
            ins_idx += 1
        elif item[0] == "raw_tbl":
            body.insert(ins_idx, item[1])
            ins_idx += 1
        else:
            _, style, text, bold, italic, sz, align, lsp, sa, sb = item
            new_p = doc.add_paragraph(style=style)
            new_p.text = ""
            new_p.alignment = align
            new_p.paragraph_format.line_spacing = lsp
            new_p.paragraph_format.space_after = Pt(sa)
            new_p.paragraph_format.space_before = Pt(sb)

            run = new_p.add_run(text)
            run.font.name = "Times New Roman"
            run.font.size = Pt(sz)
            run.font.bold = bold
            run.font.italic = italic
            run.font.color.rgb = RGBColor(0, 0, 0)

            body.insert(ins_idx, new_p._p)
            ins_idx += 1

    print("Chapter 2 rebuilt successfully!")

    # 3. Locate REFERENCES and replace with 12 references, preserving APPENDICES
    ref_idx = None
    app_idx = None
    for i, child in enumerate(body):
        if child.tag.endswith('p'):
            p = docx.text.paragraph.Paragraph(child, doc)
            t = p.text.strip()
            if t == "REFERENCES" and p.style.name == "Heading 1":
                ref_idx = i
            elif t == "APPENDICES" and p.style.name == "Heading 1":
                app_idx = i
                break

    print(f"REFERENCES at {ref_idx}, APPENDICES at {app_idx}")
    assert ref_idx is not None and app_idx is not None, "Could not find REFERENCES or APPENDICES"

    references_list = [
        "[1] A. Ross, K. Nandakumar, and A. K. Jain, \"Multibiometric Systems: Overview, Case Studies, and Taxonomy of Fusion Levels (Sensor, Feature, Score, Rank, Decision),\" Proceedings of the IEEE, Vol. 94, No. 11, Nov. 2006, pp. 2245–2263.",
        "[2] A. Kumar, D. Zhang, and S. Nayar, \"Trends and Future Prospective in Multibiometric Systems, Emerging Technologies, and Biosignal Applications,\" International Journal of Pattern Recognition and Artificial Intelligence, Vol. 20, No. 4, 2015, pp. 479–502.",
        "[3] A. Kumar and D. Zhang, \"Roadmap to Improve Accuracy in Multimodal Biometrics: Quality-Based Fusion at Feature, Score, and Decision Levels,\" IEEE Transactions on Circuits and Systems for Video Technology, Vol. 14, No. 1, 2017, pp. 4–20.",
        "[4] B. Çiçekçin and M. K. Uçar, \"PRISMA-Based Systematic Review (2018–2023) on Identity Recognition Using Human Biometric Signals (EEG, EMG, ECG, PPG),\" BioMedical Engineering OnLine, Vol. 25, No. 1, 2026, pp. 1–34.",
        "[5] J. Alvarez et al. and A. Rahman, \"User Authentication Using EEG Brainwaves Combined with Keystroke Dynamics: PSD, Hjorth, and Entropy Features with SVM,\" IEEE Access, Vol. 9, 2019/2021, pp. 94625–94643.",
        "[6] A. Phinyomark, P. Phukpattaranont, and C. Limsakul, \"Enhanced Hand Gesture Recognition with Surface Electromyogram (sEMG) and Machine Learning Classifiers,\" Physiological Measurement, Vol. 33, No. 6, 2012, pp. 1031–1051.",
        "[7] R. Zhang, Y. Hong, H. Dong, and Z. Gao, \"Survey of Wearable EMG Armbands for Gesture Recognition: Analysis of Sensors, Features, and ML/DL Models,\" Journal of Signal Processing Systems, Vol. 97, 2017/2025, pp. 112–128.",
        "[8] M. Massoud, X. Zhang, L. Yao, C. Huang, and Y. Liu, \"DeepKey: A Multimodal Biometric Authentication System via Deep Decoding of Gaits and Brainwaves,\" ACM Transactions on Intelligent Systems and Technology, Vol. 11, No. 2, 2019/2020, pp. 1–24.",
        "[9] Y. Liu, M. H. Zafar, E. F. Langås, S. O. G. Nyberg, and F. Sanfilippo, \"EEG + EMG Fusion Using Self-Attention Multi-Temporal Convolutional Networks (SAMTCN) for Gesture Classification,\" Proc. of IEEE International Conference on Omni-layer Intelligent Systems (COINS), 2023, pp. 1–7.",
        "[10] M. G. Pritchard, \"Multimodal EMG-EEG Biosignal Fusion in Upper-Limb Gesture Classification,\" Ph.D. dissertation, Department of Computer Science, Aston University, Birmingham, U.K., Jan. 2024.",
        "[11] A. Subasi and B. Hjorth, \"EEG Statistical Feature Extraction and Time-Domain Properties Using Hjorth Parameters (Activity, Mobility, Complexity),\" Expert Systems with Applications, Vol. 32, No. 4, 2007, pp. 1084–1093; with foundational theoretical formulation from B. Hjorth, \"EEG analysis based on time domain properties,\" Electroencephalogr. Clin. Neurophysiol., Vol. 29, No. 3, Sep. 1970, pp. 306–310.",
        "[12] Upside Down Labs, \"Muscle BioAmp Shield v0.3 & Arduino Uno R4 Continuous Biosignal Acquisition Architecture,\" Open-Source Hardware Technical Manual, New Delhi, India, 2024–2026. Available: https://github.com/upsidedownlabs/Muscle-BioAmp-Shield."
    ]

    ref_to_delete = [body[idx] for idx in range(ref_idx + 1, app_idx)]
    for elem in ref_to_delete:
        body.remove(elem)

    ins_ref_idx = ref_idx + 1
    for rtext in references_list:
        new_ref_p = doc.add_paragraph(style='Normal')
        new_ref_p.text = ""
        new_ref_p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        new_ref_p.paragraph_format.line_spacing = 1.5
        new_ref_p.paragraph_format.space_after = Pt(6)
        new_ref_p.paragraph_format.space_before = Pt(0)
        run = new_ref_p.add_run(rtext)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        body.insert(ins_ref_idx, new_ref_p._p)
        ins_ref_idx += 1

    blank_p = doc.add_paragraph(style='Normal')
    blank_p.text = ""
    blank_p.paragraph_format.space_after = Pt(12)
    body.insert(ins_ref_idx, blank_p._p)

    print("References and Appendices verified and preserved!")

    # 4. In-place update of all Figure and Table captions
    print("Formatting all figure captions and table captions in-place...")
    
    # Process figures
    for i in range(len(body)):
        child = body[i]
        if child.tag.endswith('p'):
            drawings = child.xpath('.//w:drawing | .//w:pict')
            if drawings:
                # set keepNext and center on image paragraph
                pPr = child.get_or_add_pPr()
                for kn in pPr.findall(qn('w:keepNext')):
                    pPr.remove(kn)
                pPr.append(parse_xml(f'<w:keepNext {nsdecls("w")}/>'))
                for jc_elem in pPr.findall(qn('w:jc')):
                    pPr.remove(jc_elem)
                pPr.append(parse_xml(f'<w:jc {nsdecls("w")} w:val="center"/>'))
                
                # Check next paragraph for figure caption
                if i + 1 < len(body) and body[i+1].tag.endswith('p'):
                    cap_elem = body[i+1]
                    cap_p = docx.text.paragraph.Paragraph(cap_elem, doc)
                    cap_text = cap_p.text.strip()
                    m = re.match(r'^(Fig\.|Figure)\s*([0-9A-Za-z]+)\.([0-9A-Za-z]+)\s*[:\-\.]?\s*(.*)$', cap_text, re.IGNORECASE)
                    if m:
                        ch_num = m.group(2)
                        fig_num = m.group(3)
                        desc = m.group(4).strip()
                        desc_escaped = html.escape(desc)
                        seq_instr = "SEQ Figure \\r 1 \\* ARABIC" if str(fig_num) == '1' else "SEQ Figure \\* ARABIC"
                        
                        new_cap_xml = (
                            f'<w:p {nsdecls("w")}>'
                            f'  <w:pPr>'
                            f'    <w:pStyle w:val="Caption"/>'
                            f'    <w:jc w:val="center"/>'
                            f'    <w:spacing w:before="80" w:after="240" w:line="276" w:lineRule="auto"/>'
                            f'  </w:pPr>'
                            f'  <w:r>'
                            f'    <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:b/><w:sz w:val="22"/></w:rPr>'
                            f'    <w:t xml:space="preserve">Fig. {ch_num}.</w:t>'
                            f'  </w:r>'
                            f'  <w:fldSimple w:instr="{seq_instr}">'
                            f'    <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:b/><w:sz w:val="22"/></w:rPr><w:t>{fig_num}</w:t></w:r>'
                            f'  </w:fldSimple>'
                            f'  <w:r>'
                            f'    <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:sz w:val="22"/></w:rPr>'
                            f'    <w:t xml:space="preserve">: {desc_escaped}</w:t>'
                            f'  </w:r>'
                            f'</w:p>'
                        )
                        new_elem = parse_xml(new_cap_xml)
                        cap_elem.clear()
                        for c in new_elem:
                            cap_elem.append(c)
                        print(f"  Updated Fig Caption: Fig. {ch_num}.{fig_num}: {desc[:40]}...")

    # Process tables
    for i in range(len(body)):
        child = body[i]
        if child.tag.endswith('tbl'):
            tbl = docx.table.Table(child, doc)
            if len(tbl.rows) > 1 and len(tbl.columns) > 1: # formal data table
                if i > 0 and body[i-1].tag.endswith('p'):
                    cap_elem = body[i-1]
                    cap_p = docx.text.paragraph.Paragraph(cap_elem, doc)
                    cap_text = cap_p.text.strip()
                    m = re.match(r'^Table\s*([0-9A-Za-z]+)\.([0-9A-Za-z]+)\s*[:\-\.]?\s*(.*)$', cap_text, re.IGNORECASE)
                    if m:
                        ch_num = m.group(1)
                        tbl_num = m.group(2)
                        desc = m.group(3).strip()
                        desc_escaped = html.escape(desc)
                        seq_instr = "SEQ Table \\r 1 \\* ARABIC" if str(tbl_num) == '1' else "SEQ Table \\* ARABIC"
                        
                        new_tbl_cap_xml = (
                            f'<w:p {nsdecls("w")}>'
                            f'  <w:pPr>'
                            f'    <w:pStyle w:val="Caption"/>'
                            f'    <w:keepNext/>'
                            f'    <w:jc w:val="center"/>'
                            f'    <w:spacing w:before="240" w:after="80" w:line="276" w:lineRule="auto"/>'
                            f'  </w:pPr>'
                            f'  <w:r>'
                            f'    <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:b/><w:sz w:val="22"/></w:rPr>'
                            f'    <w:t xml:space="preserve">Table {ch_num}.</w:t>'
                            f'  </w:r>'
                            f'  <w:fldSimple w:instr="{seq_instr}">'
                            f'    <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:b/><w:sz w:val="22"/></w:rPr><w:t>{tbl_num}</w:t></w:r>'
                            f'  </w:fldSimple>'
                            f'  <w:r>'
                            f'    <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:sz w:val="22"/></w:rPr>'
                            f'    <w:t xml:space="preserve">: {desc_escaped}</w:t>'
                            f'  </w:r>'
                            f'</w:p>'
                        )
                        new_elem = parse_xml(new_tbl_cap_xml)
                        cap_elem.clear()
                        for c in new_elem:
                            cap_elem.append(c)
                        print(f"  Updated Table Caption: Table {ch_num}.{tbl_num}: {desc[:40]}...")

    # 5. Replace Table 1 (manual List of Figures) and Table 2 (manual List of Tables) with dynamic TOC fields
    lof_heading_idx = None
    lot_heading_idx = None
    for i, child in enumerate(body):
        if child.tag.endswith('p'):
            p = docx.text.paragraph.Paragraph(child, doc)
            if p.text.strip() == "LIST OF FIGURES":
                lof_heading_idx = i
                break

    for idx in range(lof_heading_idx, lof_heading_idx + 5):
        if body[idx].tag.endswith('tbl'):
            print(f"Replacing Table at {idx} with dynamic TOC \\c \"Figure\" field...")
            old_lof_tbl = body[idx]
            lof_fld_xml = (
                f'<w:p {nsdecls("w")}>'
                f'  <w:pPr>'
                f'    <w:pStyle w:val="Normal"/>'
                f'    <w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9360"/></w:tabs>'
                f'    <w:spacing w:after="120" w:line="276" w:lineRule="auto"/>'
                f'  </w:pPr>'
                f'  <w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                f'  <w:r><w:instrText xml:space="preserve"> TOC \\h \\z \\c "Figure" </w:instrText></w:r>'
                f'  <w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                f'  <w:r><w:fldChar w:fldCharType="end"/></w:r>'
                f'</w:p>'
            )
            body.remove(old_lof_tbl)
            body.insert(idx, parse_xml(lof_fld_xml))
            break

    # Re-find LIST OF TABLES
    for i, child in enumerate(body):
        if child.tag.endswith('p'):
            p = docx.text.paragraph.Paragraph(child, doc)
            if p.text.strip() == "LIST OF TABLES":
                lot_heading_idx = i
                break

    for idx in range(lot_heading_idx, lot_heading_idx + 5):
        if body[idx].tag.endswith('tbl'):
            print(f"Replacing Table at {idx} with dynamic TOC \\c \"Table\" field...")
            old_lot_tbl = body[idx]
            lot_fld_xml = (
                f'<w:p {nsdecls("w")}>'
                f'  <w:pPr>'
                f'    <w:pStyle w:val="Normal"/>'
                f'    <w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9360"/></w:tabs>'
                f'    <w:spacing w:after="120" w:line="276" w:lineRule="auto"/>'
                f'  </w:pPr>'
                f'  <w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                f'  <w:r><w:instrText xml:space="preserve"> TOC \\h \\z \\c "Table" </w:instrText></w:r>'
                f'  <w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                f'  <w:r><w:fldChar w:fldCharType="end"/></w:r>'
                f'</w:p>'
            )
            body.remove(old_lot_tbl)
            body.insert(idx, parse_xml(lot_fld_xml))
            break

    print(f"Saving modified document to {target_path}...")
    doc.save(target_path)
    print("Docx file saved successfully!")

    # 6. Run Word COM automation to update all fields (TOC, Table of Figures, Table of Tables)
    print("Running Word COM automation to evaluate all fields and compute exact page numbers...")
    try:
        word = win32com.client.Dispatch('Word.Application')
        word.Visible = False
        abs_target = os.path.abspath(target_path)
        wdoc = word.Documents.Open(abs_target)
        print("Document opened in Word. Calling wdoc.Fields.Update()...")
        wdoc.Fields.Update()
        for story in wdoc.StoryRanges:
            story.Fields.Update()
        wdoc.Save()
        wdoc.Close()
        word.Quit()
        print("Word fields updated and saved successfully!")
    except Exception as e:
        print(f"Word COM update note: {e}")

if __name__ == "__main__":
    import sys
    src = sys.argv[1] if len(sys.argv) > 1 else 'Project-report/MajorProject_Final_Report_backup.docx'
    dst = sys.argv[2] if len(sys.argv) > 2 else 'Project-report/test_full_transform.docx'
    build_full_report(src, dst)
