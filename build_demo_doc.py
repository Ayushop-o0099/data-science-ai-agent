from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

OUT = Path("demo.docx")
NAVY = "17365D"
BLUE = "2E74B5"
MID = "1F4D78"
PALE = "E8EEF5"
TEAL = "0F766E"
LIGHT_TEAL = "E7F4F2"
AMBER = "B45309"
LIGHT_AMBER = "FFF4E5"
GRAY = "5B6573"
LIGHT = "F5F7FA"

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn("w:shd")) or OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    if shd.getparent() is None: tcPr.append(shd)

def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc; tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None: tcMar = OxmlElement("w:tcMar"); tcPr.append(tcMar)
    for m, v in (("top",top),("start",start),("bottom",bottom),("end",end)):
        node = tcMar.find(qn(f"w:{m}")) or OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(v)); node.set(qn("w:type"), "dxa")
        if node.getparent() is None: tcMar.append(node)

def set_table_geometry(table, widths_dxa, indent=120):
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblW = tblPr.find(qn("w:tblW")) or OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(sum(widths_dxa))); tblW.set(qn("w:type"), "dxa")
    if tblW.getparent() is None: tblPr.append(tblW)
    tblInd = tblPr.find(qn("w:tblInd")) or OxmlElement("w:tblInd")
    tblInd.set(qn("w:w"), str(indent)); tblInd.set(qn("w:type"), "dxa")
    if tblInd.getparent() is None: tblPr.append(tblInd)
    grid = table._tbl.tblGrid
    for child in list(grid): grid.remove(child)
    for w in widths_dxa:
        gc = OxmlElement("w:gridCol"); gc.set(qn("w:w"), str(w)); grid.append(gc)
    for row in table.rows:
        for i, cell in enumerate(row.cells):
            tcPr = cell._tc.get_or_add_tcPr(); tcW = tcPr.find(qn("w:tcW")) or OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(widths_dxa[i])); tcW.set(qn("w:type"), "dxa")
            if tcW.getparent() is None: tcPr.append(tcW)
            set_cell_margins(cell); cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

def set_font(run, size=None, color=None, bold=None, italic=None, name="Calibri"):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    if size: run.font.size = Pt(size)
    if color: run.font.color.rgb = RGBColor.from_string(color)
    if bold is not None: run.bold = bold
    if italic is not None: run.italic = italic

def add_numbering(doc):
    numbering = doc.part.numbering_part.element
    max_abs = max([int(x.get(qn("w:abstractNumId"))) for x in numbering.findall(qn("w:abstractNum"))] or [0])
    max_num = max([int(x.get(qn("w:numId"))) for x in numbering.findall(qn("w:num"))] or [0])
    def make(fmt, text, abs_id, num_id):
        abstract = OxmlElement("w:abstractNum"); abstract.set(qn("w:abstractNumId"), str(abs_id))
        lvl = OxmlElement("w:lvl"); lvl.set(qn("w:ilvl"), "0")
        start = OxmlElement("w:start"); start.set(qn("w:val"), "1"); lvl.append(start)
        nf = OxmlElement("w:numFmt"); nf.set(qn("w:val"), fmt); lvl.append(nf)
        lt = OxmlElement("w:lvlText"); lt.set(qn("w:val"), text); lvl.append(lt)
        jc = OxmlElement("w:lvlJc"); jc.set(qn("w:val"), "left"); lvl.append(jc)
        pPr = OxmlElement("w:pPr"); tabs = OxmlElement("w:tabs"); tab=OxmlElement("w:tab"); tab.set(qn("w:val"),"num"); tab.set(qn("w:pos"),"540"); tabs.append(tab); pPr.append(tabs)
        ind=OxmlElement("w:ind"); ind.set(qn("w:left"),"540"); ind.set(qn("w:hanging"),"270"); pPr.append(ind); lvl.append(pPr)
        abstract.append(lvl); numbering.append(abstract)
        num=OxmlElement("w:num"); num.set(qn("w:numId"),str(num_id)); aid=OxmlElement("w:abstractNumId"); aid.set(qn("w:val"),str(abs_id)); num.append(aid); numbering.append(num)
    make("decimal", "%1.", max_abs+1, max_num+1); make("bullet", "•", max_abs+2, max_num+2)
    return max_num+1, max_num+2

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
sec.header_distance, sec.footer_distance = Inches(.4), Inches(.45)

styles = doc.styles
normal = styles["Normal"]; normal.font.name="Calibri"; normal.font.size=Pt(11); normal.font.color.rgb=RGBColor.from_string("222222")
normal.paragraph_format.space_before=Pt(0); normal.paragraph_format.space_after=Pt(6); normal.paragraph_format.line_spacing=1.25
for name, size, color, before, after in [("Heading 1",16,BLUE,18,10),("Heading 2",13,BLUE,14,7),("Heading 3",12,MID,10,5)]:
    s=styles[name]; s.font.name="Calibri"; s.font.size=Pt(size); s.font.bold=True; s.font.color.rgb=RGBColor.from_string(color)
    s.paragraph_format.space_before=Pt(before); s.paragraph_format.space_after=Pt(after); s.paragraph_format.keep_with_next=True

num_id, bullet_id = add_numbering(doc)

def item(text, numbered=False, bold_lead=None):
    p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(4); p.paragraph_format.line_spacing=1.25
    numPr=OxmlElement("w:numPr"); ilvl=OxmlElement("w:ilvl"); ilvl.set(qn("w:val"),"0"); nid=OxmlElement("w:numId"); nid.set(qn("w:val"),str(num_id if numbered else bullet_id)); numPr.append(ilvl); numPr.append(nid); p._p.get_or_add_pPr().append(numPr)
    if bold_lead and text.startswith(bold_lead): set_font(p.add_run(bold_lead), bold=True); p.add_run(text[len(bold_lead):])
    else: p.add_run(text)
    return p

def callout(label, text, fill=LIGHT_TEAL, accent=TEAL):
    t=doc.add_table(rows=1, cols=1); set_table_geometry(t,[9360]); t.alignment=WD_TABLE_ALIGNMENT.LEFT
    c=t.cell(0,0); shade(c,fill); p=c.paragraphs[0]; p.paragraph_format.space_after=Pt(0)
    set_font(p.add_run(label+"  "), bold=True, color=accent); p.add_run(text)
    doc.add_paragraph().paragraph_format.space_after=Pt(0)

def table(headers, rows, widths):
    t=doc.add_table(rows=1, cols=len(headers)); t.style="Table Grid"; t.alignment=WD_TABLE_ALIGNMENT.LEFT
    for i,h in enumerate(headers):
        shade(t.rows[0].cells[i], PALE); p=t.rows[0].cells[i].paragraphs[0]; p.paragraph_format.space_after=Pt(0); set_font(p.add_run(h),bold=True,color=NAVY,size=10)
    for row in rows:
        cells=t.add_row().cells
        for i,val in enumerate(row):
            p=cells[i].paragraphs[0]; p.paragraph_format.space_after=Pt(0); set_font(p.add_run(str(val)),size=9.5)
    set_table_geometry(t,widths); doc.add_paragraph().paragraph_format.space_after=Pt(0); return t

def pagebreak(): doc.add_page_break()

# Running header/footer
h=sec.header.paragraphs[0]; h.alignment=WD_ALIGN_PARAGRAPH.RIGHT; set_font(h.add_run("DATA AUTOPILOT  |  DEMO PLAYBOOK"),size=8.5,color=GRAY,bold=True)
f=sec.footer.paragraphs[0]; f.alignment=WD_ALIGN_PARAGRAPH.CENTER; set_font(f.add_run("Data Autopilot • Live demonstration guide"),size=8.5,color=GRAY)

# Cover
doc.add_paragraph().paragraph_format.space_after=Pt(90)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; set_font(p.add_run("DEMO PLAYBOOK"),size=10,color=TEAL,bold=True)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(8); set_font(p.add_run("Data Autopilot"),size=30,color=NAVY,bold=True)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(22); set_font(p.add_run("A step-by-step live demo of a conversational data-science agent"),size=15,color=BLUE)
callout("DEMO PROMISE", "Turn a raw dataset into a reusable analysis package: profile, quality checks, cleaning, charts, correlations, predictive models, forecasts, reports, and downloadable artifacts - all through natural-language requests.")
doc.add_paragraph().paragraph_format.space_after=Pt(80)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; set_font(p.add_run("Prepared for product demos, academic reviews, and technical presentations"),size=10.5,color=GRAY,italic=True)

pagebreak(); doc.add_heading("1. Demo at a glance",1)
callout("POSITIONING", "Data Autopilot is not presented as a universally better language model. It is a purpose-built data-science workbench that combines conversation with deterministic tools, persistent dataset context, and downloadable results.")
doc.add_heading("Recommended 20-25 minute run",2)
table(["Time","Segment","Proof point"],[
    ("0-2 min","Open and orient","Dedicated analytics workspace and session history"),("2-5 min","Upload a dataset","Automatic profiling and cached understanding"),("5-10 min","Inspect and clean","Quality checks plus a new downloadable clean file"),("10-14 min","Explore","Statistics, correlations, and generated chart"),("14-19 min","Model","Automatic comparison, saved pipeline, and evaluation"),("19-22 min","Advanced features","Forecasting, public data, football prediction, memory"),("22-25 min","Compare and close","Show repeatable artifacts, not only prose")
],[1080,3240,5040])
doc.add_heading("What you need",2)
for x in ["Running app: http://127.0.0.1:8000", "Primary demo file: storage/uploads/fifa_match_predictions_dataset.csv", "Optional business file: storage/uploads/online_shoppers_intention_sample.csv", "Optional time-series file: a CSV with at least 40 dated periods and a numeric value column", "Chrome or Edge if you want to show voice input"]: item(x)
doc.add_heading("Before the audience arrives",2)
for x in ["Confirm the health endpoint returns status ok and the home page loads.","Keep the demo dataset folder open for fast uploads.","Create a fresh chat so previous outputs do not distract.","Use dark or light theme to match the room; increase browser zoom if presenting remotely.","Run one training request beforehand if the machine is slow, but perform a fresh run during the demo when time permits."]: item(x, numbered=True)

pagebreak(); doc.add_heading("2. Live demo script",1)
doc.add_heading("Step 1 - Orient the audience",2)
item("Open http://127.0.0.1:8000 and point out the chat list, New chat button, rename control, dataset attachment area, prompt suggestions, theme toggle, and voice input.")
item("Say: 'This interface is a persistent analytics workbench. Each chat keeps its own messages and attached dataset context.'")
callout("SHOW", "Create a new chat, rename it 'FIFA Demo', switch the theme once, and return to the original theme.", LIGHT_AMBER, AMBER)
doc.add_heading("Step 2 - Upload and understand a dataset",2)
item("Attach storage/uploads/fifa_match_predictions_dataset.csv.")
item("Wait for the dataset card. Highlight rows, columns, duplicates, missing cells, preview, detected problem type, possible target, and suggested next steps.")
item("Explain that profile, statistics, missing-value analysis, and quality checks are cached for reuse in later turns.")
callout("EXPECTED", "A dataset-loaded summary, preview table, automatic understanding, download report link, and clickable next-step prompts.")
doc.add_heading("Step 3 - Ask for plain-language insights",2)
callout("PROMPT", "Give me the main insights in simple terms. Mention important distributions, data limitations, and what I should investigate next.", LIGHT, BLUE)
item("Point out that the response is grounded in the attached file and keeps the same dataset in context without re-uploading it.")

doc.add_heading("Step 4 - Profile, statistics, and missing values",2)
for prompt in ["Profile this dataset and summarize the numeric and categorical columns.","Show descriptive statistics and explain the unusual values.","Find missing values and tell me which columns need attention."]:
    callout("PROMPT", prompt, LIGHT, BLUE)
item("Verify that the answers contain measured values from the dataset, not generic advice.")

pagebreak(); doc.add_heading("3. Data-quality and exploration features",1)
doc.add_heading("Step 5 - Run the quality report",2)
callout("PROMPT", "Show the complete data quality report. Check duplicates, constant columns, high-cardinality columns, missingness, and risky fields.", LIGHT, BLUE)
item("Highlight concrete counts and flagged columns. Explain that the agent routes the request to a dedicated quality tool.")
doc.add_heading("Step 6 - Create a cleaned copy",2)
callout("PROMPT", "Improve data quality and create a cleaned CSV. Keep the original unchanged and explain every change.", LIGHT, BLUE)
item("Download the cleaned CSV from the response.")
item("Emphasize conservative cleaning: placeholder normalization, duplicate handling, type cleanup, and imputation where supported.")
item("Show the before/after missing-cell or row counts and the change summary.")
callout("DIFFERENTIATOR", "The result is an actual file generated by a repeatable tool. The conversation becomes an executable data workflow, not merely a list of suggested pandas commands.")
doc.add_heading("Step 7 - Explore correlations",2)
callout("PROMPT", "Show the strongest correlations. Explain direction, strength, and why correlation does not prove causation.", LIGHT, BLUE)
item("Point out that the correlation tool computes relationships on the uploaded data and the response adds interpretation and caveats.")
doc.add_heading("Step 8 - Generate a chart",2)
callout("PROMPT", "Create a clear chart of the match results. Choose the best chart type, label it, and explain the takeaway.", LIGHT, BLUE)
item("Show the rendered chart inside the chat and explain that it is stored as a downloadable/reusable artifact.")
doc.add_heading("Optional chart follow-up",3)
callout("PROMPT", "Analyze the chart you just created. Describe patterns, possible anomalies, and anything that could mislead the viewer.", LIGHT, BLUE)
item("This demonstrates chart context plus optional vision-based chart analysis when configured.")

pagebreak(); doc.add_heading("4. Machine-learning workflow",1)
doc.add_heading("Step 9 - Train and compare models",2)
callout("PROMPT", "Train and compare models. Detect a suitable target, prevent identifier or outcome leakage, show the leaderboard and metrics, and save the best complete pipeline.", LIGHT, BLUE)
for x in ["Automatic target and task-type detection (classification or regression).","Numeric and categorical preprocessing inside a complete pipeline.","Baseline comparison across linear/logistic, decision tree, random forest, and gradient boosting models as appropriate.","Holdout metrics and a ranked leaderboard.","Leakage and identifier safeguards.","A downloadable .pkl preprocessing-and-model pipeline."]: item(x)
callout("PRESENTER NOTE", "Describe scores as reproducible holdout estimates, not production guarantees. A polished demo should model responsible interpretation, not just high accuracy.", LIGHT_AMBER, AMBER)
doc.add_heading("Step 10 - Test the saved model",2)
item("Click 'Test model with CSV' beside the downloaded model pipeline.")
item("Upload a compatible labeled CSV.")
item("Show evaluated row count, target column, relevant metrics, and the predictions CSV download.")
callout("DIFFERENTIATOR", "The user can move from natural-language intent to a saved pipeline, then evaluate that same artifact on another file without leaving the workspace.")
doc.add_heading("Step 11 - Clean and retrain in one request",2)
callout("PROMPT", "Clean the dataset and retrain the models using the cleaned version. Summarize cleaning changes and compare the new winner.", LIGHT, BLUE)
item("This compound request demonstrates planning and multi-tool execution rather than a single isolated answer.")

pagebreak(); doc.add_heading("5. Advanced agent features",1)
doc.add_heading("Time-series forecasting",2)
item("Start a new chat and upload a dataset with a date column, numeric value column, and at least 40 aggregated periods.")
callout("PROMPT", "Forecast the next 12 periods. Detect the date and value columns, train the forecaster, show the chart, and give me the forecast CSV.", LIGHT, BLUE)
item("Show the forecast chart, downloadable CSV, and saved model artifact. The implemented forecaster uses an LSTM workflow.")
doc.add_heading("Public dataset discovery and import",2)
callout("PROMPT", "Find a verified public dataset for predicting online shopper purchase intention. Show suitable options and their provenance.", LIGHT, BLUE)
callout("FOLLOW-UP", "Import the best suitable dataset and profile it.", LIGHT, TEAL)
item("Explain that the agent can search a curated OpenML-backed catalog, download data, retain metadata/provenance, and continue analysis in the same chat.")
doc.add_heading("Autonomous football prediction",2)
item("Use a fresh chat with no uploaded dataset.")
callout("PROMPT", "Predict FIFA final Brazil vs France using public data.", LIGHT, BLUE)
for x in ["Downloads curated historical international results and records provenance.","Builds chronological pre-match features using only information available before each match.","Validates on the latest 20% of matches.","Returns team probabilities plus historical-data and model downloads."]: item(x)
callout("CAUTION", "Frame the prediction as an analytical estimate, never a guaranteed sporting result.", LIGHT_AMBER, AMBER)
doc.add_heading("Conversation and user memory",2)
for prompt in ["My name is Alex and I prefer short explanations with business examples.","What do you remember about my preferences?", "Using this dataset, explain the best model in the style I prefer."]:
    callout("PROMPT", prompt, LIGHT, BLUE)
item("Show session history, search, rename, delete, response regeneration, stop generation, and cross-session user-profile memory where configured.")

pagebreak(); doc.add_heading("6. Feature coverage checklist",1)
table(["Feature","Demo action","Evidence to show"],[
    ("File support","Upload CSV; optionally XLS/XLSX/JSON","Dataset card and preview"),("Profiling","Ask for profile","Rows, columns, types, duplicates, memory"),("Statistics","Ask for descriptive statistics","Computed numeric summary"),("Missing values","Ask for missing-value report","Counts and percentages"),("Quality","Run full quality report","Constants, cardinality, risky fields"),("Cleaning","Request cleaned copy","Change log and CSV download"),("Correlation","Ask for strongest relationships","Coefficients and interpretation"),("Visualization","Request a chart","Inline image artifact"),("Chart analysis","Ask agent to inspect chart","Visual interpretation"),("AutoML","Train and compare","Leaderboard, metrics, best pipeline"),("Model evaluation","Use Test model with CSV","Metrics and predictions download"),("Forecasting","Forecast dated values","Chart, CSV, model"),("Public data","Search and import","Provenance and downloaded source"),("Football predictor","Brazil vs France prompt","Probabilities, source, model"),("RAG/context","Ask follow-ups about cached analysis","Grounded continuity"),("Reports","Click dataset report","Markdown report download"),("UX","Voice, theme, history, rename, search","Visible interface behavior")
],[2340,3240,3780])

pagebreak(); doc.add_heading("7. How Data Autopilot differs from ChatGPT or Claude",1)
callout("FAIR COMPARISON", "ChatGPT and Claude are broad general-purpose assistants and may also analyze files, write code, browse, or use tools depending on product tier and configuration. Data Autopilot's distinction is its dedicated, inspectable workflow for this project - not a claim that those products cannot perform data analysis.")
table(["Dimension","Data Autopilot in this project","General-purpose assistant experience"],[
    ("Primary job","Conversational data-science workbench","Broad writing, reasoning, coding, and knowledge tasks"),("Dataset state","Dataset is attached to a named session and cached across analysis turns","File context and persistence depend on product, session, and limits"),("Routing","Intent router and planner select specialized project tools","Tool selection is platform-dependent and less project-specific"),("Outputs","Stores charts, cleaned CSVs, forecasts, reports, sourced data, predictions, and model pipelines","Often returns prose/code; artifacts vary by enabled tools"),("Model lifecycle","Trains baseline pipelines, saves the winner, and tests it on another CSV","Can guide or execute analysis, but an end-to-end saved pipeline flow may require a coding workspace"),("Reproducibility","Dedicated deterministic tools compute profile, quality, cleaning, correlation, and metrics","A conversational answer may mix analysis and explanation unless a tool/runtime is explicitly used"),("Domain workflow","Built-in public-data import and chronological football prediction flow","Requires prompting, research, code, and validation assembled for the task"),("Interface","Analytics-focused cards, previews, status steps, downloads, and model evaluator","General chat interface optimized for many task types"),("Control","Local code, storage, prompts, tools, and safeguards are inspectable and extensible","Hosted product internals are managed by the provider")
],[1800,3780,3780])
doc.add_heading("A strong 30-second explanation",2)
callout("SAY THIS", "'ChatGPT and Claude are excellent general assistants. Data Autopilot is narrower and operational: it remembers which dataset belongs to the session, routes each request to a specialized analysis tool, caches computed context, and returns durable outputs such as cleaned data, charts, forecasts, reports, predictions, and trained pipelines. The value is a repeatable data-science workflow wrapped in conversation.'")
doc.add_heading("Avoid these claims",2)
for x in ["'It is smarter than ChatGPT or Claude.'", "'The model is always accurate.'", "'Correlation proves the cause.'", "'Cleaning is automatically safe for every business rule.'", "'A sports forecast guarantees the result.'"]: item(x)

pagebreak(); doc.add_heading("8. Presenter run-of-show",1)
doc.add_heading("Opening (45 seconds)",2)
item("'Most chatbots can discuss data science. This demo shows an agent that performs the workflow: it reads a real file, computes evidence, creates artifacts, trains and evaluates models, and preserves context in a dedicated workspace.'")
doc.add_heading("Narration cues",2)
for lead,text in [("After upload:","'The agent has built reusable dataset context before I ask the first question.'"),("After quality:","'These are measured issues from the file, not a generic checklist.'"),("After cleaning:","'The original remains unchanged; the clean copy and change log are downloadable.'"),("After chart:","'The answer is both an explanation and a saved visual artifact.'"),("After AutoML:","'The winner includes preprocessing, so it is a usable pipeline rather than a model name.'"),("At close:","'Conversation is the control surface; specialized tools and persistent artifacts do the work.'")]:
    item(lead+" "+text,bold_lead=lead)
doc.add_heading("Recovery prompts if a request is ambiguous",2)
for x in ["Analyze the currently attached dataset only.","Use [column name] as the target and treat this as classification.","Create a bar chart of [category] by count.","Clean the file conservatively and do not drop columns unless they are empty.","Explain the error in plain language and tell me the minimum data requirement."]: callout("PROMPT",x,LIGHT,BLUE)
doc.add_heading("Closing checklist",2)
for x in ["Every claimed feature was demonstrated or clearly labeled optional.","At least one computed result was validated against the dataset preview.","At least one artifact was downloaded.","Model metrics were described as estimates.","The comparison with ChatGPT and Claude remained specific and fair.","The audience saw how to continue: upload a file, ask a goal, inspect evidence, download outputs."]: item("[ ] "+x)

pagebreak(); doc.add_heading("9. Troubleshooting and fallback plan",1)
table(["Issue","Likely cause","Demo-safe response"],[
    ("Page does not load","Server stopped or port unavailable","Restart app.py and reopen 127.0.0.1:8000"),("Upload fails","Unsupported/invalid file or server error","Use the included CSV and show the friendly error message"),("Training fails","Too few labeled rows or unsuitable target","Choose a target explicitly or switch to the FIFA sample"),("Forecast fails","Fewer than 40 periods or no detectable numeric series","Use a prepared dated CSV and name both columns in the prompt"),("Voice input unavailable","Browser lacks SpeechRecognition","Use Chrome/Edge or type the same prompt"),("Public data unavailable","Network or source issue","Use previously downloaded data and explain provenance"),("LLM response fails","Missing/invalid provider configuration","Demonstrate deterministic upload/profile tools and inspect .env privately"),("Long operation","Training/download in progress","Narrate the visible tool-status steps; use a prepared output only as backup")
],[2160,2880,4320])
doc.add_heading("Final note",2)
callout("BEST DEMO PRINCIPLE", "Lead with evidence. Show the dataset, the computed numbers, the generated files, and the saved pipeline. The strongest distinction is not eloquent text; it is that the agent converts a conversational request into inspectable data-science work.")

# Keep table headers repeating and prevent row splitting.
for t in doc.tables:
    trPr=t.rows[0]._tr.get_or_add_trPr(); hdr=OxmlElement("w:tblHeader"); hdr.set(qn("w:val"),"true"); trPr.append(hdr)
    for row in t.rows:
        pr=row._tr.get_or_add_trPr(); cant=OxmlElement("w:cantSplit"); pr.append(cant)

doc.core_properties.title = "Data Autopilot Demo Playbook"
doc.core_properties.subject = "Step-by-step project demonstration guide"
doc.core_properties.author = "Data Autopilot Project Team"
doc.save(OUT)
print(OUT.resolve())
