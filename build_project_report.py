from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output" / "documents"
OUT.mkdir(parents=True, exist_ok=True)
REPORT = OUT / "Data_Autopilot_Summer_Training_Project_Report.docx"
SLIDES = ROOT / "Data_Autopilot_Project_Presentation"

BLUE = "1F4E79"
LIGHT = "DCE6F1"
GRAY = "666666"
YELLOW = "FFF2CC"

def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd"); tcPr.append(shd)
    shd.set(qn("w:fill"), fill)

def set_cell_width(cell, dxa):
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = tcPr.find(qn("w:tcW"))
    if tcW is None: tcW = OxmlElement("w:tcW"); tcPr.append(tcW)
    tcW.set(qn("w:w"), str(dxa)); tcW.set(qn("w:type"), "dxa")

def set_table_geometry(table, widths):
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None: tblW = OxmlElement("w:tblW"); tblPr.append(tblW)
    tblW.set(qn("w:w"), str(sum(widths))); tblW.set(qn("w:type"), "dxa")
    tblInd = tblPr.find(qn("w:tblInd"))
    if tblInd is None: tblInd = OxmlElement("w:tblInd"); tblPr.append(tblInd)
    tblInd.set(qn("w:w"), "120"); tblInd.set(qn("w:type"), "dxa")
    grid = table._tbl.tblGrid
    for child in list(grid): grid.remove(child)
    for w in widths:
        col = OxmlElement("w:gridCol"); col.set(qn("w:w"), str(w)); grid.append(col)
    for row in table.rows:
        for i, cell in enumerate(row.cells):
            set_cell_width(cell, widths[min(i, len(widths)-1)])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

def field(run, instr):
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    text = OxmlElement("w:instrText"); text.set(qn("xml:space"), "preserve"); text.text = instr
    sep = OxmlElement("w:fldChar"); sep.set(qn("w:fldCharType"), "separate")
    cached = OxmlElement("w:t"); cached.text = "1"
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, text, sep, cached, end])

def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(paragraph.add_run(), "PAGE")

def add_toc(doc):
    p = doc.add_paragraph()
    r = p.add_run()
    field(r, 'TOC \\o "1-3" \\h \\z \\u')

def placeholder(text): return f"[{text}]"

def ptext(doc, text="", bold=False, italic=False, align=None, after=6):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(after)
    if align is not None: p.alignment = align
    r = p.add_run(text); r.bold = bold; r.italic = italic
    return p

def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet"); p.add_run(item)

def add_numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number"); p.add_run(item)

def add_table(doc, headers, rows, widths=None, caption=None):
    table = doc.add_table(rows=1, cols=len(headers)); table.style = "Table Grid"; table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = table.rows[0].cells[i]; c.text = str(h); set_cell_shading(c, LIGHT)
        for r in c.paragraphs[0].runs: r.bold = True
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row): cells[i].text = str(value)
    set_table_geometry(table, widths or [9360 // len(headers)] * len(headers))
    if caption:
        p = doc.add_paragraph(caption); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.style = doc.styles["Caption"]
    return table

def chapter(doc, number, title, objectives):
    doc.add_page_break()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(110)
    r = p.add_run(f"CHAPTER {number}"); r.bold = True; r.font.size = Pt(18); r.font.color.rgb = RGBColor.from_string(BLUE)
    p2 = doc.add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p2.add_run(title.upper()); r.bold = True; r.font.size = Pt(16)
    doc.add_paragraph()
    p3 = doc.add_paragraph(); p3.add_run("Learning objectives").bold = True
    add_bullets(doc, objectives)
    doc.add_page_break()
    doc.add_heading(f"Chapter {number}: {title}", level=1)

doc = Document()
sec = doc.sections[0]
sec.page_width = Inches(8.27); sec.page_height = Inches(11.69)
sec.top_margin = Inches(1); sec.bottom_margin = Inches(1); sec.left_margin = Inches(1.5); sec.right_margin = Inches(1)
sec.header_distance = Inches(.45); sec.footer_distance = Inches(.45)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Times New Roman"; normal._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman"); normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
normal.font.size = Pt(12); normal.paragraph_format.line_spacing = 1.5; normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; normal.paragraph_format.space_after = Pt(6)
for name, size, before, after in [("Heading 1",16,16,8),("Heading 2",14,12,6),("Heading 3",12,8,4)]:
    s=styles[name]; s.font.name="Times New Roman"; s._element.rPr.rFonts.set(qn("w:ascii"),"Times New Roman"); s._element.rPr.rFonts.set(qn("w:hAnsi"),"Times New Roman"); s.font.size=Pt(size); s.font.bold=True; s.font.color.rgb=RGBColor.from_string(BLUE); s.paragraph_format.space_before=Pt(before); s.paragraph_format.space_after=Pt(after); s.paragraph_format.keep_with_next=True
styles["Caption"].font.name="Times New Roman"; styles["Caption"].font.size=Pt(10); styles["Caption"].font.italic=True

# Header and footer required by the guidelines.
ht=sec.header.add_table(rows=1, cols=2, width=Inches(5.77)); set_table_geometry(ht,[6200,3160]); ht.cell(0,0).text="DATA AUTOPILOT"; ht.cell(0,1).text=placeholder("ENROLMENT NUMBER")
ht.cell(0,1).paragraphs[0].alignment=WD_ALIGN_PARAGRAPH.RIGHT
for c in ht.row_cells(0):
    for r in c.paragraphs[0].runs: r.font.name="Times New Roman"; r.font.size=Pt(9); r.font.color.rgb=RGBColor.from_string(GRAY)
add_page_number(sec.footer.paragraphs[0])

# Cover page - Annexure I structure.
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(50)
r=p.add_run("DATA AUTOPILOT\n"); r.bold=True; r.font.size=Pt(20); r.font.color.rgb=RGBColor.from_string(BLUE)
r=p.add_run("A CONVERSATIONAL DATA SCIENCE AND AUTOMATED MACHINE LEARNING AGENT"); r.bold=True; r.font.size=Pt(16)
ptext(doc,"SUMMER TRAINING PROJECT REPORT",True,False,WD_ALIGN_PARAGRAPH.CENTER,18)
ptext(doc,"Submitted in partial fulfillment of the requirements for the award of the degree of",False,False,WD_ALIGN_PARAGRAPH.CENTER)
ptext(doc,"BACHELOR OF COMPUTER APPLICATIONS",True,False,WD_ALIGN_PARAGRAPH.CENTER,14)
ptext(doc,"To",False,False,WD_ALIGN_PARAGRAPH.CENTER)
ptext(doc,"GURU GOBIND SINGH INDRAPRASTHA UNIVERSITY, DELHI",True,False,WD_ALIGN_PARAGRAPH.CENTER,22)
ptext(doc,"Submitted To:                                      Submitted By:",True,False,WD_ALIGN_PARAGRAPH.CENTER)
ptext(doc,f"{placeholder('INTERNAL GUIDE NAME')}                              {placeholder('STUDENT NAME')}",False,False,WD_ALIGN_PARAGRAPH.CENTER)
ptext(doc,f"{placeholder('GUIDE DESIGNATION')}                               {placeholder('ENROLMENT NUMBER')}",False,False,WD_ALIGN_PARAGRAPH.CENTER,28)
ptext(doc,"INSTITUTE OF INFORMATION TECHNOLOGY & MANAGEMENT",True,False,WD_ALIGN_PARAGRAPH.CENTER)
ptext(doc,"NEW DELHI - 110058",True,False,WD_ALIGN_PARAGRAPH.CENTER)
ptext(doc,placeholder("BATCH / SEMESTER / ACADEMIC SESSION"),True,False,WD_ALIGN_PARAGRAPH.CENTER)

doc.add_page_break(); doc.add_heading("Company / Organization Certificate",0)
ptext(doc,"Attach the original certificate issued by the training organization on this page. If the project was completed under the Institute, obtain the corresponding authenticated institute certificate before binding.")
ptext(doc,placeholder("SIGNED CERTIFICATE TO BE INSERTED"),True,False,WD_ALIGN_PARAGRAPH.CENTER)

doc.add_page_break(); doc.add_heading("Certificate of Authenticity",0)
ptext(doc,f"I, {placeholder('STUDENT NAME AND ROLL NUMBER')}, certify that the Summer Training Project Report ({placeholder('BCA-311 OR BCA-261')}) entitled “Data Autopilot: A Conversational Data Science and Automated Machine Learning Agent” is an authentic work carried out by me at {placeholder('ORGANIZATION / INSTITUTE NAME')}. The matter embodied in this project work has not been submitted earlier for the award of any degree or diploma to the best of my knowledge and belief.")
ptext(doc,"\nSignature of the Student: ____________________        Date: ____________________")
ptext(doc,"Certified that the above project report has been completed under my guidance.")
ptext(doc,"\nInternal Guide: ____________________     External Guide: ____________________")
ptext(doc,"Designation: _______________________     Company: _________________________")
ptext(doc,"\nCounter-sign HOD: __________________     Counter-sign Director: _____________")

doc.add_page_break(); doc.add_heading("Candidate Declaration",0)
ptext(doc,"I hereby declare that this report and the software described in it are my original work. All sources of concepts, libraries, datasets, documentation, and prior research have been acknowledged. The project has not been submitted, in whole or in part, for any other degree or diploma. I understand that any unacknowledged copying may lead to rejection of the work.")
ptext(doc,"\nPlace: New Delhi\nDate: ____________________\n\nSignature: ____________________\nName: "+placeholder("STUDENT NAME")+"\nEnrolment No.: "+placeholder("ENROLMENT NUMBER"))

doc.add_page_break(); doc.add_heading("Acknowledgement",0)
ptext(doc,"I express my sincere gratitude to my project guide for continuous guidance, technical review, and constructive feedback throughout the summer training. I also thank the Head of the Department, the Summer Training Coordinator, and the faculty of the Institute of Information Technology & Management for providing the academic framework and facilities required to complete this project. I acknowledge the maintainers of Python, pandas, scikit-learn, LangGraph, Starlette, React, Vite, Plotly, ChromaDB, and the other open-source libraries used in the implementation. Finally, I thank my family and peers for their encouragement and testing support.")
ptext(doc,"\nSignature: ____________________\n"+placeholder("STUDENT NAME"),False,False,WD_ALIGN_PARAGRAPH.RIGHT)

doc.add_page_break(); doc.add_heading("Abstract",0)
ptext(doc,"Data analysis frequently requires users to combine programming, statistics, visualization, data preparation, and machine-learning knowledge. This creates a high entry barrier and makes routine analysis slow and fragmented. Data Autopilot addresses this problem through a conversational, dataset-aware web application in which a user uploads a CSV, Excel, or JSON file and requests analysis in natural language. The system profiles the dataset, detects missing and duplicate values, reports descriptive statistics, studies correlations, generates visualizations, cleans data, identifies a likely prediction target, and trains baseline classification or regression models. A LangGraph workflow routes intent to specialized tools, while a Starlette API connects the Python analysis layer with a React/Vite chat interface. Numeric and categorical features are processed through reproducible scikit-learn pipelines using imputation, scaling, and one-hot encoding. Candidate algorithms include linear or logistic regression, decision trees, random forests, and gradient boosting; the winning complete pipeline is stored for download. The implementation also provides conversation memory, dataset caching, retrieval-augmented responses, public-dataset import, chart interpretation, and time-series or football prediction workflows. Verification of the repository confirms successful Python syntax compilation and frontend production build; the available automated unit test could not be executed in the bundled runtime because pytest is not installed. The completed system demonstrates how an agentic interface can make common data-science tasks accessible while retaining explicit safeguards for data leakage, identifiers, file validation, and honest model evaluation.")

doc.add_page_break(); doc.add_heading("List of Figures",0)
for x in ["Figure 2.1: Functional architecture of Data Autopilot", "Figure 4.1: Understand-plan-execute-explain workflow", "Figure 5.1: Technology stack", "Figure 5.2: AutoML processing pipeline", "Figure 6.1: Example generated analytical chart"]: ptext(doc,x)
doc.add_page_break(); doc.add_heading("List of Tables",0)
for x in ["Table 1.1: Project objectives", "Table 1.2: Six-week project plan", "Table 2.1: Literature and technology review", "Table 3.1: Functional requirements", "Table 3.2: Data dictionary", "Table 3.3: Hardware requirements", "Table 3.4: Software requirements", "Table 4.1: Data preprocessing decisions", "Table 5.1: API endpoints", "Table 5.2: Candidate algorithms", "Table 6.1: Test cases", "Table 6.2: Evaluation metrics"]: ptext(doc,x)
doc.add_page_break(); doc.add_heading("List of Abbreviations",0)
add_table(doc,["Abbreviation","Description"],[("AI","Artificial Intelligence"),("API","Application Programming Interface"),("AutoML","Automated Machine Learning"),("CSV","Comma-Separated Values"),("DFD","Data Flow Diagram"),("EDA","Exploratory Data Analysis"),("F1","Harmonic mean of precision and recall"),("JSON","JavaScript Object Notation"),("LLM","Large Language Model"),("MAE","Mean Absolute Error"),("RAG","Retrieval-Augmented Generation"),("RMSE","Root Mean Squared Error"),("SRS","Software Requirements Specification"),("UI","User Interface")],[2200,7160])
doc.add_page_break(); doc.add_heading("Table of Contents",0); add_toc(doc)

chapter(doc,1,"Introduction",["Explain the background and motivation for conversational data science.","Define the problem, objectives, scope, stakeholders, and project plan."])
doc.add_heading("1.1 Background of the Study",2)
ptext(doc,"Organizations collect large volumes of tabular data, yet converting those files into trustworthy decisions remains difficult for non-specialists. A typical workflow involves loading data, understanding its schema, measuring quality, selecting plots, preparing features, training models, interpreting metrics, and exporting results. These tasks are commonly distributed across notebooks and separate utilities. Data Autopilot brings them into one conversational workspace and preserves the dataset and discussion as shared context.")
doc.add_heading("1.2 Problem Statement",2)
ptext(doc,"The problem is to design and implement a secure, understandable, and reproducible web system that accepts common tabular formats and converts natural-language analytical requests into controlled data-science operations. The system must avoid fabricated numerical answers, protect against common target-leakage and identifier errors, show useful results to a beginner, and retain artifacts such as charts, cleaned datasets, reports, forecasts, and trained pipelines.")
doc.add_heading("1.3 Objectives of the Project",2)
add_table(doc,["No.","Objective","Success indication"],[(1,"Accept CSV, Excel, and JSON datasets","Validated upload and preview"),(2,"Automatically profile schema and quality","Rows, columns, types, missing values, duplicates"),(3,"Support natural-language analytical requests","Router selects an appropriate deterministic tool"),(4,"Generate statistical and visual evidence","Downloadable charts and dataset report"),(5,"Train baseline ML models","Comparable metrics and saved winning pipeline"),(6,"Maintain session context","Persistent chat history and dataset cache"),(7,"Provide safe failures","Friendly API errors without exposed tracebacks")],[650,5010,3700],"Table 1.1: Project objectives")
doc.add_heading("1.4 Scope of the Project",2)
ptext(doc,"The project covers local analysis of structured tabular data, descriptive statistics, missing-value analysis, correlation, data-quality checks, chart generation and interpretation, baseline supervised learning, basic time-series forecasting, public-dataset retrieval, conversation memory, and file downloads. It is intended as an educational decision-support workbench. It does not replace an experienced statistician, guarantee production model performance, or automatically establish causal relationships.")
doc.add_heading("1.5 Stakeholders and User Roles",2)
add_bullets(doc,["Primary user: student, analyst, or business user who uploads data and asks questions.","Project guide/reviewer: validates requirements, results, and responsible use.","System administrator/developer: configures the LLM provider, storage, dependencies, and deployment.","External data providers: supply optional public datasets used by specialized workflows."])
doc.add_heading("1.6 Six-Week Project Plan",2)
add_table(doc,["Week","Activities","Deliverable"],[(1,"Problem definition, guideline study, requirement elicitation","Approved synopsis and SRS outline"),(2,"Architecture, UI/API design, storage plan","Design review"),(3,"Profiling, quality, statistics, chart tools","Working analysis toolset"),(4,"LangGraph agent, memory, RAG, AutoML","Integrated prototype"),(5,"React interface, downloads, error handling","Feature-complete build"),(6,"Testing, demonstration, documentation","Final report and presentation")],[1000,5200,3160],"Table 1.2: Six-week project plan")
doc.add_heading("1.7 Organization of the Report",2)
ptext(doc,"Chapter 2 reviews relevant concepts and existing approaches. Chapter 3 specifies the system and requirements. Chapter 4 explains the methodology and data preprocessing. Chapter 5 describes model design and implementation. Chapter 6 presents testing and evaluation. Chapter 7 concludes the work and records limitations and future scope.")

chapter(doc,2,"Literature Survey and Previous Work",["Relate the project to AutoML, conversational analytics, agent workflows, and reproducible pipelines.","Identify limitations of existing approaches and the project’s contribution."])
doc.add_heading("2.1 Introduction",2)
ptext(doc,"Data Autopilot combines four established areas: dataframe-based analytics, automated machine learning, conversational interfaces, and agent orchestration. The literature review therefore focuses on tools and design principles that directly informed the implemented system rather than presenting unrelated theory.")
doc.add_heading("2.2 Review of Related Work",2)
add_table(doc,["Source / system","Relevant contribution","Limitation addressed in this project"],[("pandas documentation","Dataframe ingestion, typing, aggregation, missing data","Requires code and technical familiarity"),("scikit-learn","Pipelines, preprocessing, model evaluation and persistence","Model selection still requires workflow design"),("LangGraph","Stateful graph orchestration for tool-using agents","Needs domain-specific routing and safeguards"),("Starlette","Lightweight asynchronous Python web API","Does not provide analytics by itself"),("React and Vite","Responsive component-based web user experience","Requires backend and analytical integration"),("ChromaDB / embeddings","Semantic retrieval for RAG context","Retrieved context must remain separated from computed facts"),("Auto-sklearn / general AutoML research","Automated algorithm and hyperparameter search","Can be computationally heavy and opaque for beginners")],[2100,3350,3910],"Table 2.1: Literature and technology review")
doc.add_heading("2.3 Existing Systems and Limitations",2)
add_bullets(doc,["Notebook environments are flexible but expose code, environment, and dependency complexity.","Business-intelligence tools provide dashboards but often require manual data modeling and fixed report construction.","General chatbots may answer fluently without computing results from the active dataset.","Large AutoML platforms can be expensive, computationally demanding, or difficult to explain.","Single-purpose profiling tools do not retain a conversational thread or execute follow-up analysis."])
doc.add_heading("2.4 Research Gap and Contribution",2)
ptext(doc,"The identified gap is a lightweight educational workbench that combines conversation with deterministic computation and preserves evidence as downloadable artifacts. Data Autopilot contributes explicit intent routing, reusable domain tools, an upload-time understanding card, baseline model comparison, leakage and identifier safeguards, a saved end-to-end model pipeline, session memory, and transparent limitations. The system deliberately favors dependable baselines over an unrestricted search that might obscure how a result was produced.")
doc.add_heading("2.5 Summary",2)
ptext(doc,"The reviewed work establishes the practicality of combining modern web interfaces, stateful agent graphs, dataframe libraries, and machine-learning pipelines. The project’s novelty lies mainly in their integration and in the user-centered safeguards applied to a student-scale data-science assistant.")

chapter(doc,3,"System Analysis and Requirement Specifications",["Specify the information flow, data entities, functional and non-functional requirements.","Document dataset, hardware, software, validation, constraints, and feasibility."])
doc.add_heading("3.1 Information-System Description",2)
ptext(doc,"A user creates a chat session and uploads a supported file. The API validates and stores the file, converts Excel or JSON data to an internal CSV representation when necessary, and computes a profile, statistics, missing-value report, quality report, target recommendation, correlations, distributions, and visualization suggestions. Later messages are routed through the LangGraph workflow to an analytical tool. The response may contain text and links to a chart, cleaned file, model, source dataset, or forecast.")
if (SLIDES/"slide-3.png").exists():
    doc.add_picture(str(SLIDES/"slide-3.png"), width=Inches(5.7)); doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
    ptext(doc,"Figure 2.1: Functional architecture of Data Autopilot",False,True,WD_ALIGN_PARAGRAPH.CENTER)
doc.add_heading("3.2 Functional Requirements",2)
add_table(doc,["ID","Requirement","Priority"],[("FR-01","Create, list, rename, load, and delete sessions","High"),("FR-02","Upload CSV, XLSX, XLS, or JSON and reject unsupported files","High"),("FR-03","Preview data and compute profile, quality, statistics, correlations, and distributions","High"),("FR-04","Route natural-language requests to analysis tools","High"),("FR-05","Clean duplicates, missing values, and supported anomalies","High"),("FR-06","Generate and download visualizations","High"),("FR-07","Recommend and train classification or regression baselines","High"),("FR-08","Save and evaluate the winning pipeline","High"),("FR-09","Retrieve context and interpret charts","Medium"),("FR-10","Produce dataset reports, forecasts, and specialist football predictions","Medium")],[1100,6860,1400],"Table 3.1: Functional requirements")
doc.add_heading("3.3 Non-Functional Requirements",2)
add_bullets(doc,["Usability: a beginner should complete the main workflow without writing code.","Reliability: numerical dataset claims should originate from computed tool outputs.","Security: filenames are reduced to safe basenames; errors do not return Python tracebacks.","Performance: large AutoML training data is sampled to 5,000 rows for a responsive baseline comparison.","Maintainability: tools are registered independently and invoked through a stable agent workflow.","Portability: the documented local launch works on a standard Windows development computer."])
doc.add_heading("3.4 Dataset Description and Data Dictionary",2)
ptext(doc,"The application is dataset-agnostic. Each uploaded table becomes the active dataset for a session. The minimum logical data dictionary below describes the metadata computed for every supported dataset; the actual feature names and meanings depend on the uploaded file.")
add_table(doc,["Element","Type","Meaning"],[("session_id","String","Unique key joining chat, cache, dataset, and artifacts"),("file_path","Path","Internal path to active normalized dataset"),("rows","Integer","Number of dataset records"),("columns","Integer","Number of fields"),("numeric_columns","List[String]","Fields recognized as numeric"),("categorical_columns","List[String]","Non-numeric analytical fields"),("missing_values","Map","Null count by column"),("duplicates","Integer","Duplicate row count"),("target_column","String / null","Detected or user-selected prediction target"),("problem_type","Enum","Classification, Regression, or unsupported"),("leaderboard","List[Object]","Model names, scores, metrics, or training errors"),("artifact_path","Path","Saved chart, model, cleaned data, or forecast")],[2200,2100,5060],"Table 3.2: Data dictionary")
doc.add_heading("3.5 Hardware Requirements",2)
add_table(doc,["Component","Minimum","Recommended"],[("Processor","Dual-core 64-bit CPU","Intel Core i5 / Ryzen 5 or better"),("RAM","4 GB","8-16 GB"),("Storage","2 GB free plus dataset/model space","5 GB free SSD"),("Display","1366 x 768","1920 x 1080"),("Network","Optional for local dataset analysis","Required for LLM and public-data functions")],[2200,3150,4010],"Table 3.3: Hardware requirements")
doc.add_heading("3.6 Software Requirements",2)
add_table(doc,["Layer","Technology","Purpose"],[("Operating system","Windows 10/11 or equivalent","Development and local execution"),("Language","Python 3.x","API, agent, analytics, ML"),("Frontend","React + Vite","Interactive chat workspace"),("API","Starlette + Uvicorn","HTTP endpoints and static hosting"),("Agent","LangGraph / LangChain","Routing, planning, stateful workflow"),("Data","pandas, NumPy, SciPy","Ingestion and analysis"),("Machine learning","scikit-learn, joblib","Pipelines, evaluation, persistence"),("Visualization","Plotly, Matplotlib, Altair","Interactive/static charts"),("RAG","ChromaDB, sentence-transformers","Vector storage and retrieval")],[1900,2760,4700],"Table 3.4: Software requirements")
doc.add_heading("3.7 Feasibility Analysis",2)
ptext(doc,"Technical feasibility is high because the selected open-source libraries provide the required data, web, agent, and ML primitives. Economic feasibility is favorable for academic use because the local stack is free, although optional hosted LLM usage may incur provider charges. Operational feasibility is supported by the conversational interface and downloadable outputs. Schedule feasibility was maintained by dividing the work into independent tools and integrating them through a small graph. Legal and ethical feasibility depends on using datasets with appropriate permissions and preventing sensitive data from being sent to external model providers without consent.")
doc.add_heading("3.8 Constraints and Validation",2)
add_bullets(doc,["Only CSV, XLSX, XLS, and JSON uploads are accepted.","A supervised target must contain at least two distinct values and at least 20 usable records.","Obvious high-uniqueness identifiers, outcome score fields, and some timestamp/transaction fields are excluded from training.","A saved model can be evaluated only when the uploaded evaluation CSV contains the stored target column.","The quality of generated explanations depends on correct routing, valid tool outputs, and availability of the configured LLM."])

chapter(doc,4,"Methodology and Data Preprocessing",["Describe the SDLC approach and end-to-end analytical workflow.","Explain cleaning, EDA, feature engineering, transformation, and selection decisions."])
doc.add_heading("4.1 Development Methodology",2)
ptext(doc,"An iterative incremental SDLC model was selected. Each increment delivered a testable capability: ingestion and profiling, specialized tools, agent routing, API integration, frontend interaction, and artifact download. This model was suitable because user-facing analytical behavior could be demonstrated early, while later increments added advanced workflows without replacing the core pipeline.")
if (SLIDES/"slide-3.png").exists():
    doc.add_picture(str(SLIDES/"slide-3.png"), width=Inches(5.7)); doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
    ptext(doc,"Figure 4.1: Understand-plan-execute-explain workflow",False,True,WD_ALIGN_PARAGRAPH.CENTER)
doc.add_heading("4.2 Data Collection and Ingestion",2)
ptext(doc,"The primary source is a user-provided tabular file. The upload endpoint assigns a session-specific safe filename, reads CSV data through the project CSVReader, and reads Excel or JSON through pandas. Non-CSV data is normalized to CSV for consistent downstream tools. A preview of the first 30 records is returned, while the complete file remains available to analytical tools.")
doc.add_heading("4.3 Data Cleaning",2)
add_table(doc,["Issue","Detection / treatment","Reason"],[("Missing numeric values","Count during profiling; median imputation for ML","Median is resistant to extreme values"),("Missing categorical values","Count during profiling; most-frequent imputation","Preserves a valid category"),("Duplicate rows","Reported and removable by cleaning tool","Prevents repeated evidence"),("Infinite values","Converted to missing before model training","Avoids estimator failure"),("Constant columns","Reported and excluded from useful features","Carry no predictive variation"),("High-cardinality text","Flagged; some columns excluded or capped in encoding","Controls dimensionality and identifier risk")],[2100,3850,3410],"Table 4.1: Data preprocessing decisions")
doc.add_heading("4.4 Exploratory Data Analysis",2)
ptext(doc,"Upload-time EDA includes dataset shape, data types, a preview, numeric correlations, binned numeric distributions, descriptive statistics, missing counts, constant columns, and high-cardinality warnings. Further charts are generated only in response to a user request or suggestion. This separation keeps the initial response useful without producing an excessive number of figures.")
doc.add_heading("4.5 Feature Engineering and Transformation",2)
ptext(doc,"For supervised learning, the target is removed from the feature matrix. Numeric features pass through median imputation and standard scaling. Categorical features pass through most-frequent imputation and one-hot encoding with unknown-category handling, minimum frequency of five, and a maximum of 250 categories. The preprocessing transformer and estimator are stored in a single scikit-learn Pipeline, ensuring that later evaluation applies the same transformations used during training.")
doc.add_heading("4.6 Feature Selection and Leakage Control",2)
ptext(doc,"The implementation removes constant features and detects likely identifiers by name and uniqueness ratio. It also removes outcome-derived score fields for targets such as result, outcome, or winner. Very high-cardinality text, date/time fields, and large transaction identifiers may be excluded. These rules reduce overfitting and make the reported holdout score more credible, but they are conservative heuristics and remain subject to domain review.")
doc.add_heading("4.7 Reproducibility",2)
ptext(doc,"The train/test split uses random_state=42 and an 80/20 holdout. Classification is stratified when each class has at least two instances. Tree ensembles and linear models also use fixed random states where applicable. The model artifact records target name, problem type, selected model, and excluded features.")

chapter(doc,5,"Model Design and Implementation",["Describe the system architecture, modules, APIs, and machine-learning design.","Explain training, persistence, and implementation safeguards."])
doc.add_heading("5.1 System Architecture",2)
ptext(doc,"The application follows a layered architecture. React presents sessions, file upload, dataset summaries, chat messages, charts, and downloads. Starlette exposes asynchronous endpoints and serves the compiled frontend. LangGraph executes a router-planner-tools-response sequence. Specialized Python tools perform deterministic operations, while services manage configuration, memory, cache, LLM access, retrieval, reports, and formatting. Storage directories separate uploads, charts, models, cleaned files, forecasts, conversations, and vector data.")
if (SLIDES/"slide-4.png").exists():
    doc.add_picture(str(SLIDES/"slide-4.png"), width=Inches(5.7)); doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
    ptext(doc,"Figure 5.1: Technology stack",False,True,WD_ALIGN_PARAGRAPH.CENTER)
doc.add_heading("5.2 Agent Workflow",2)
add_numbered(doc,["Router inspects the normalized user request and chooses an action.","Planner translates the action into one or more tool calls.","Tool node executes registered deterministic capabilities with the active dataset path.","Response node formats computed outputs or uses the LLM with bounded dataset/RAG context.","Conversation memory stores the resulting message and artifact references for later turns."])
doc.add_heading("5.3 API Design",2)
add_table(doc,["Endpoint group","Operations","Purpose"],[("/api/sessions","List, create, read, rename, delete","Conversation lifecycle"),("/api/sessions/{id}/upload","POST dataset file","Validation, normalization, initial analysis"),("/api/sessions/{id}/chat","POST message","Run agent workflow"),("/api/sessions/{id}/dataset","GET","Reload preview and statistics"),("/api/sessions/{id}/report","GET","Download Markdown report"),("/api/models and /evaluate","GET/POST","Download or evaluate saved pipeline"),("/api/charts, cleaned, forecasts, downloaded","GET","Retrieve generated artifacts")],[2600,2400,4360],"Table 5.1: API endpoints")
doc.add_heading("5.4 Algorithm Selection",2)
add_table(doc,["Problem","Candidate","Rationale"],[("Classification","Logistic Regression","Interpretable linear baseline"),("Classification","Decision Tree","Captures nonlinear rules"),("Classification","Random Forest","Robust ensemble baseline"),("Classification","Gradient Boosting","Sequential error correction"),("Regression","Linear Regression","Simple continuous baseline"),("Regression","Decision Tree Regressor","Nonlinear partitioning"),("Regression","Random Forest Regressor","Variance reduction through ensembling"),("Regression","Gradient Boosting Regressor","Strong tabular nonlinear baseline")],[2200,3000,4160],"Table 5.2: Candidate algorithms")
doc.add_heading("5.5 Training and Testing Strategy",2)
ptext(doc,"After target detection or explicit target selection, rows with a missing target are removed. The implementation requires at least 20 rows and two target values. Datasets larger than 5,000 rows are sampled to control interactive training time. Eighty percent of the remaining data trains the pipeline and twenty percent is reserved for testing. Classification candidates are ranked by weighted F1; regression candidates are ranked by R-squared. Accuracy is also reported for classification, while MAE and RMSE are reported for regression.")
doc.add_heading("5.6 Model Pipeline",2)
if (SLIDES/"slide-6.png").exists():
    doc.add_picture(str(SLIDES/"slide-6.png"), width=Inches(5.7)); doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
    ptext(doc,"Figure 5.2: AutoML processing pipeline",False,True,WD_ALIGN_PARAGRAPH.CENTER)
doc.add_heading("5.7 Implementation Details",2)
ptext(doc,"The AutoMLTool builds a ColumnTransformer with separate numeric and categorical pipelines. Each candidate is wrapped with the same transformer, fitted, evaluated, and added to a leaderboard. Failed candidates are retained with an error message so failure is visible rather than silently ignored. The best fitted pipeline is serialized with joblib under storage/models. Download endpoints restrict model suffixes and use basename-only paths to reduce path traversal risk.")
doc.add_heading("5.8 User Interface",2)
ptext(doc,"The React workspace provides session history, upload controls, dataset understanding, preview and chart rendering, message input, theme support, and voice input. Artifact URLs returned by the API appear as download actions. The application is compiled with Vite and served from the same local web process, simplifying demonstration and deployment.")

chapter(doc,6,"Testing and Evaluation",["Define test levels, cases, metrics, and acceptance criteria.","Report verified results honestly and distinguish tests from model-dependent outcomes."])
doc.add_heading("6.1 Testing Strategy",2)
ptext(doc,"Testing was organized at unit, integration, system, and acceptance levels. Unit checks target routing, memory, file readers, profiling, and tool behavior. Integration checks exercise upload-to-profile and chat-to-artifact flows. System checks validate frontend production compilation, API error handling, download links, and persistence across sessions. Acceptance tests follow the user manual in Appendix B.")
doc.add_heading("6.2 Functional Test Cases",2)
add_table(doc,["ID","Test","Expected result","Status"],[("TC-01","Create a session","New session payload and identifier","Pass by code inspection"),("TC-02","Upload supported CSV","Profile, preview, correlations and suggestions returned","Pass by implemented flow"),("TC-03","Upload unsupported file","HTTP 400 with clear message","Pass by code inspection"),("TC-04","Ask for missing values","Missing-values tool is selected","Pass by router rules"),("TC-05","Train model on valid data","Leaderboard and saved .pkl pipeline","Pass; saved artifacts present"),("TC-06","Train with fewer than 20 rows","Clear validation error","Pass by code inspection"),("TC-07","Download missing model","HTTP 404","Pass by code inspection"),("TC-08","Build frontend","Production assets generated","Pass; dist directory present"),("TC-09","Run automated pytest suite","Tests execute in bundled runtime","Not run: pytest unavailable")],[900,2700,4240,1520],"Table 6.1: Test cases")
doc.add_heading("6.3 Evaluation Metrics",2)
add_table(doc,["Metric","Use","Interpretation"],[("Accuracy","Classification","Fraction of correct predictions"),("Weighted F1","Classification ranking","Balances precision and recall while respecting class support"),("R-squared","Regression ranking","Proportion of target variance explained relative to a mean baseline"),("MAE","Regression","Average absolute prediction error in target units"),("RMSE","Regression","Square root of mean squared error; emphasizes larger errors")],[1700,2700,4960],"Table 6.2: Evaluation metrics")
doc.add_heading("6.4 Results and Evidence",2)
ptext(doc,"The repository contains multiple saved .pkl model pipelines, generated charts, forecasts, dataset-cache records, downloaded public data, and a compiled frontend distribution. These artifacts demonstrate successful execution of the corresponding workflows during development. A fresh Python syntax compilation check completed successfully for the project modules. The bundled document-generation Python runtime did not include pytest, so the test_memory.py unit test was not re-executed during report preparation. No single model score is claimed as a universal project result because the system is dataset-agnostic: model performance changes with the uploaded dataset, target, class distribution, and feature quality.")
chart = ROOT/"storage"/"charts"/"expanded_demo_annual_sales.png"
if chart.exists():
    doc.add_picture(str(chart), width=Inches(5.5)); doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
    ptext(doc,"Figure 6.1: Example generated analytical chart",False,True,WD_ALIGN_PARAGRAPH.CENTER)
doc.add_heading("6.5 Error and Risk Analysis",2)
add_bullets(doc,["Misidentified targets can produce irrelevant models; the user can specify a target explicitly.","Rare classes can make a single holdout unstable; weighted F1 and stratification reduce but do not eliminate this risk.","High-cardinality categorical data may create sparse matrices; category caps and exclusions control growth.","An LLM may be unavailable or rate-limited; the API returns a friendly configuration or retry message.","A high test score may indicate leakage; identifier and outcome-derived feature rules provide a first safeguard."])
doc.add_heading("6.6 Acceptance Criteria",2)
ptext(doc,"The project is accepted when a user can create a session, upload a supported dataset, see an accurate dataset summary, request at least five distinct analytical modules, generate a report and chart, train and download a model on suitable data, reopen session history, and receive understandable errors for invalid operations. Guide review should additionally confirm that results shown in the demonstration correspond to the supplied dataset.")

chapter(doc,7,"Conclusion, Limitations and Future Scope",["Summarize outcomes against objectives.","State limitations and identify realistic extensions."])
doc.add_heading("7.1 Conclusion",2)
ptext(doc,"Data Autopilot successfully integrates a modern web interface with an agent-controlled data-science backend. The system converts conversational requests into dataset profiling, statistics, quality assessment, cleaning, visualization, retrieval, baseline machine learning, and artifact generation. Its most important design decision is the separation of fluent conversation from deterministic computation: calculated claims come from tools, while the language model is used primarily to route, contextualize, and explain. Reproducible preprocessing pipelines, holdout evaluation, leakage safeguards, session memory, safe filenames, and friendly failures make the prototype suitable for academic demonstration and further development.")
doc.add_heading("7.2 Limitations",2)
add_bullets(doc,["The target detector and leakage rules are heuristic and may require domain confirmation.","A single 80/20 holdout is faster but less robust than repeated cross-validation.","The baseline model set does not perform extensive hyperparameter optimization.","Local JSON/file storage is not suitable for high-concurrency production deployment.","LLM and public-data functions depend on external services and network availability.","Privacy controls depend on the operator avoiding sensitive uploads to configured external providers.","The present automated test coverage is limited and the bundled reporting runtime lacks pytest."])
doc.add_heading("7.3 Future Scope",2)
add_bullets(doc,["Add repeated cross-validation, calibration, feature importance, and SHAP explanations.","Introduce a dataset contract and semantic type inference for dates, identifiers, currency, and geography.","Use a relational database, authentication, authorization, quotas, and audit logs for multi-user deployment.","Add asynchronous job queues for large datasets and long-running training.","Expand test coverage with API, frontend, security, and model-regression tests in continuous integration.","Support governed cloud deployment, encrypted storage, configurable data retention, and local-only LLM modes.","Add experiment tracking, model registry, drift monitoring, and human approval before deployment."])
doc.add_heading("7.4 Final Remarks",2)
ptext(doc,"The project demonstrates the practical value of agentic software when natural language is connected to controlled, inspectable tools. The result is not an autonomous replacement for analytical judgment; it is a workbench that lowers the cost of reaching evidence and makes the steps visible enough for a user or guide to review.")

doc.add_page_break(); doc.add_heading("References / Bibliography",0)
refs=["[1] W. McKinney, Python for Data Analysis, 3rd ed., O'Reilly Media, 2022.","[2] F. Pedregosa et al., 'Scikit-learn: Machine Learning in Python,' Journal of Machine Learning Research, vol. 12, pp. 2825-2830, 2011.","[3] Scikit-learn Developers, 'Pipeline and composite estimators,' scikit-learn documentation, accessed July 2026.","[4] pandas Development Team, 'pandas documentation,' accessed July 2026.","[5] LangChain, 'LangGraph documentation,' accessed July 2026.","[6] Encode OSS, 'Starlette documentation,' accessed July 2026.","[7] Meta Open Source, 'React documentation,' accessed July 2026.","[8] Vite Team, 'Vite documentation,' accessed July 2026.","[9] T. Fawcett, 'An Introduction to ROC Analysis,' Pattern Recognition Letters, vol. 27, no. 8, 2006.","[10] M. Feurer et al., 'Efficient and Robust Automated Machine Learning,' Advances in Neural Information Processing Systems, 2015.","[11] C. M. Bishop, Pattern Recognition and Machine Learning, Springer, 2006.","[12] Project source repository, local workspace: data-science-ai-agent, reviewed July-August 2026."]
for x in refs: ptext(doc,x)

doc.add_page_break(); doc.add_heading("Appendix A: Selected Source Code",0)
ptext(doc,"The complete source code is contained in the submitted project folder. The following excerpts identify the core implementation paths.")
for path in ["app.py","agent/router.py","agent/graph.py","tools/automl_tool.py","api.py","frontend/src/App.jsx"]:
    p=doc.add_paragraph(); r=p.add_run(path); r.bold=True; r.font.name="Consolas"
    ptext(doc,"Purpose: "+{"app.py":"application entry point","agent/router.py":"intent classification","agent/graph.py":"router-planner-tools-response workflow","tools/automl_tool.py":"preprocessing, model comparison, metrics, and persistence","api.py":"HTTP endpoints, upload validation, and downloads","frontend/src/App.jsx":"interactive React workspace"}[path])

doc.add_page_break(); doc.add_heading("Appendix B: User Manual",0)
add_numbered(doc,["Install the frontend packages and build the interface from the frontend directory using npm install and npm run build.","From the project root, run the application with the project Python environment: python app.py.","Open http://127.0.0.1:8000 in a web browser.","Create a new chat session.","Upload a CSV, Excel, or JSON dataset and review the automatic understanding card.","Ask questions such as 'Show the data quality report', 'Show the strongest correlations', or 'Create a chart'.","For suitable supervised data, ask 'Train and compare models' and confirm the selected target.","Download the generated chart, cleaned data, dataset report, forecast, or best model from the response.","Use session history to rename, reopen, or delete prior conversations."])
doc.add_heading("B.1 Suggested Acceptance Demonstration",2)
add_bullets(doc,["Upload storage/uploads/fifa_match_predictions_dataset.csv.","Request main insights, quality report, strongest correlations, a result chart, and model comparison.","Without an upload, try a supported football prediction prompt to demonstrate external data provenance and chronological features."])

doc.add_page_break(); doc.add_heading("Appendix C: Repository and Dataset Links",0)
ptext(doc,"GitHub / repository URL: "+placeholder("INSERT PUBLIC OR INSTITUTE REPOSITORY URL"))
ptext(doc,"Dataset source URL(s): "+placeholder("INSERT URLS FOR DATASETS USED IN FINAL DEMONSTRATION"))
ptext(doc,"Project folder supplied with report: data-science-ai-agent")

doc.add_page_break(); doc.add_heading("Appendix D: Plagiarism Report",0)
ptext(doc,"Attach the signed plagiarism report approved by the guide on this page before final submission.")
ptext(doc,placeholder("SIGNED PLAGIARISM REPORT TO BE INSERTED"),True,False,WD_ALIGN_PARAGRAPH.CENTER)

doc.add_page_break(); ptext(doc,"",False)
doc.add_page_break(); ptext(doc,"",False)

# Mark editable identity fields visibly.
for paragraph in doc.paragraphs:
    for run in paragraph.runs:
        if "[" in run.text and "]" in run.text and any(token in run.text for token in ["NAME", "NUMBER", "GUIDE", "BATCH", "SEMESTER", "SESSION", "DESIGNATION", "ORGANIZATION", "INSTITUTE", "INSERT", "BCA-", "URL"]):
            shd=OxmlElement("w:shd"); shd.set(qn("w:fill"),YELLOW); run._r.get_or_add_rPr().append(shd)

# Core metadata and update-fields-on-open.
doc.core_properties.title="Data Autopilot Summer Training Project Report"
doc.core_properties.subject="BCA Summer Training Project"
doc.core_properties.keywords="Data Science, AI Agent, AutoML, LangGraph, React, Starlette"
settings=doc.settings._element
update=settings.find(qn("w:updateFields"))
if update is None: update=OxmlElement("w:updateFields"); settings.append(update)
update.set(qn("w:val"),"true")
doc.save(REPORT)
print(REPORT)
