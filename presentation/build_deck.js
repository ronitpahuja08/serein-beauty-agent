// Builds Serein_Presentation.pptx from the project's own result files.
// Run: NODE_PATH=<folder with pptxgenjs, react-icons, react, react-dom, sharp> node presentation/build_deck.js <skill apply_theme.js>
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');
const React = require('react');
const ReactDOMServer = require('react-dom/server');
const sharp = require('sharp');
const fa = require('react-icons/fa');

const ROOT = path.resolve(__dirname, '..');
const read = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
const exists = (p) => fs.existsSync(path.join(ROOT, p));

// ---------- numbers from result files ----------
const products = read('data/products.json');
const guidance = read('data/guidance.json');
const offers = read('data/demo_offers.json');
const retrieval = read('data/retrieval_evaluation.json');
const register = read('data/test_register.json');
const prompt = exists('data/prompt_experiment.json') ? read('data/prompt_experiment.json') : null;
const image = read('research/image_v2_results.json');
const nProducts = products.length;
const nIndia = products.filter((p) => p.india_tagged).length;
const nGuidance = guidance.length;
const nOffers = (Array.isArray(offers) ? offers : offers.offers || []).length;
const regCases = register.cases || register.rows || register.results || [];
const regTotal = register.total || regCases.length;
const regPass = register.pass !== undefined ? register.pass : regCases.filter((c) => c.result === 'PASS' || c.passed).length;
const cmp = retrieval.settings_comparison;
const baseRow = cmp.find((r) => r.threshold === 0.65 && r.guidance_boost === 0.03 && r.lexical_rescue === false);
const appRow = cmp.find((r) => r.threshold === 0.65 && r.guidance_boost === 0.03 && r.lexical_rescue === true);
const nDocs = retrieval.app_setting.documents;
const unitTests = process.env.UNIT_TESTS || '59';

const pct = (x) => (x * 100).toFixed(1);
const imageTasks = [];
const labelOf = { acne_type: 'Acne type (5 labels)', scin: 'SCIN conditions (5 labels)', acne04: 'ACNE04 severity' };
for (const [key, t] of Object.entries(image.tasks)) {
  const s = t.nested_cv_v2 && t.nested_cv_v2.summary;
  if (!s || !t.majority_class_baseline) continue;
  imageTasks.push({
    key, label: labelOf[key] || key, n: t.n_images,
    acc: pct(s.accuracy.mean_over_repeats), lo: pct(s.accuracy.ci95_group_bootstrap[0]), hi: pct(s.accuracy.ci95_group_bootstrap[1]),
    f1: pct(s.macro_f1.mean_over_repeats), base: pct(t.majority_class_baseline.accuracy),
  });
}

// ACNE04 severity on the same 280 fold-0 test images (earlier models: reused_split_not_blind in image_v2_results.json)
const ft = read('research/acne04_finetune_results.json').test_selected_head;
const reused = image.tasks.acne04.reused_split_not_blind;
const majority = Math.max(...ft.confusion.map((row) => row.reduce((a, b) => a + b, 0)));
const severe = ft.confusion[2][2] + '/' + ft.confusion[2].reduce((a, b) => a + b, 0);
const acne04Bars = [
  { label: 'Most common grade', value: (100 * majority) / ft.n },
  { label: 'Frozen v1', value: 100 * reused.v1_config_recomputed_here.accuracy },
  { label: 'Frozen v2', value: 100 * reused.v2_selected_on_train_only.accuracy },
  { label: 'Fine-tuned', value: 100 * ft.accuracy },
];

// ---------- theme ----------
const THEME = {
  name: 'Serein',
  headFontFace: 'Cambria',
  bodyFontFace: 'Calibri',
  colors: {
    dk1: '2A1A2E', lt1: 'FFFFFF', dk2: '5B4660', lt2: 'F7EFF2',
    accent1: 'A8456F', accent2: '6E9A8B', accent3: 'E7B7C6', accent4: '34594F', accent5: 'C98B5B', accent6: '8A7F96',
    hlink: 'A8456F', folHlink: '6E9A8B',
  },
};
const HEX = THEME.colors;

async function icon(Comp, color, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: '#' + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return 'image/png;base64,' + buf.toString('base64');
}

async function build(applyThemePath) {
  const pres = new pptxgen();
  pres.layout = 'LAYOUT_16x9'; // 10 x 5.625 in
  pres.title = 'Serein — evidence-grounded beauty shopping assistant';
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  pres.defineSlideMaster({
    title: 'Title dark',
    background: { color: C.text1 },
    objects: [
      { placeholder: { options: { name: 'title', type: 'title', x: 0.7, y: 1.55, w: 8.6, h: 1.2, fontSize: 54, bold: true, color: C.background1, fontFace: THEME.headFontFace, valign: 'bottom', align: 'left', margin: 0 }, text: '' } },
      { placeholder: { options: { name: 'body', type: 'body', x: 0.7, y: 2.9, w: 8.2, h: 1.4, fontSize: 20, color: C.accent3, valign: 'top', margin: 0 }, text: '' } },
    ],
  });
  pres.defineSlideMaster({
    title: 'Content light',
    background: { color: C.background1 },
    margin: [0.5, 0.5, 0.5, 0.5],
    objects: [
      { placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.3, w: 9, h: 0.75, fontSize: 32, bold: true, color: C.text1, fontFace: THEME.headFontFace, valign: 'middle', align: 'left', margin: 0 }, text: '' } },
      { text: { text: 'Serein · beauty shopping assistant', options: { x: 0.5, y: 5.2, w: 5, h: 0.25, fontSize: 10, color: C.accent6, margin: 0 } } },
    ],
    slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.25, fontSize: 10, color: C.accent6, align: 'right' },
  });
  pres.defineSlideMaster({
    title: 'Closing dark',
    background: { color: C.text1 },
    objects: [
      { placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.3, w: 9, h: 0.75, fontSize: 32, bold: true, color: C.background1, fontFace: THEME.headFontFace, valign: 'middle', align: 'left', margin: 0 }, text: '' } },
    ],
    slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.25, fontSize: 10, color: C.accent3, align: 'right' },
  });

  const card = (slide, name, x, y, w, h, fill = C.background2) =>
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { type: 'none' }, rectRadius: 0.12, objectName: name });
  const circleIcon = async (slide, name, Comp, x, y, d, fill = C.accent1) => {
    slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: 'none' }, objectName: name + ' circle' });
    slide.addImage({ data: await icon(Comp, 'FFFFFF'), x: x + d * 0.25, y: y + d * 0.25, w: d * 0.5, h: d * 0.5, objectName: name + ' icon' });
  };

  // 1. Title
  pres.addSection({ title: 'Opening' });
  let s = pres.addSlide({ masterName: 'Title dark', sectionTitle: 'Opening' });
  s.addText('Serein', { placeholder: 'title' });
  s.addText('An evidence-grounded beauty shopping assistant that cites its sources and says when it cannot answer', { placeholder: 'body' });
  s.addText('Retrieval-augmented generation over product labels and dermatology guidance · Streamlit · local models', {
    x: 0.7, y: 4.6, w: 8.6, h: 0.4, fontSize: 12, color: C.accent6, margin: 0, isTextBox: true, objectName: 'Tagline' });
  s.addNotes('0:00–0:20. Introduce Serein: a shopping assistant for skincare that answers only from sources it can cite. The business idea is a hypothesis, not a validated product.');

  // 2. Problem
  pres.addSection({ title: 'Problem and evidence' });
  s = pres.addSlide({ masterName: 'Content light', sectionTitle: 'Problem and evidence' });
  s.addText('Shoppers face three gaps', { placeholder: 'title' });
  const gaps = [
    [fa.FaTags, 'Variants', 'One product name covers several sizes and formulations, so a price or review may belong to a different item.'],
    [fa.FaRupeeSign, 'Prices', 'Offers are scattered across sellers, delivery costs are hidden, and screenshots of prices go stale quickly.'],
    [fa.FaFlask, 'Claims', 'Ingredient lists are hard to read, and advice online rarely says where it comes from.'],
  ];
  for (let i = 0; i < 3; i++) {
    const x = 0.5 + i * 3.1;
    card(s, `Gap card ${i + 1}`, x, 1.3, 2.8, 2.9);
    await circleIcon(s, `Gap ${i + 1}`, gaps[i][0], x + 0.3, 1.55, 0.7);
    s.addText(gaps[i][1], { x: x + 0.3, y: 2.4, w: 2.3, h: 0.45, fontSize: 20, bold: true, color: C.text1, fontFace: THEME.headFontFace, margin: 0, isTextBox: true, objectName: `Gap ${i + 1} heading` });
    s.addText(gaps[i][2], { x: x + 0.3, y: 2.9, w: 2.3, h: 1.2, fontSize: 14, color: C.text2, margin: 0, valign: 'top', isTextBox: true, objectName: `Gap ${i + 1} text` });
  }
  s.addText('Serein answers from sources it can cite and says so when it cannot.', {
    x: 0.5, y: 4.45, w: 9, h: 0.45, fontSize: 16, italic: true, color: C.accent1, margin: 0, isTextBox: true, objectName: 'Takeaway' });
  s.addNotes('0:20–0:45. Three gaps: which exact variant, what a fair delivered price is, and what an ingredient does. Our answer is grounding plus honest refusals.');

  // 3. Evidence
  s = pres.addSlide({ masterName: 'Content light', sectionTitle: 'Problem and evidence' });
  s.addText('What the assistant knows', { placeholder: 'title' });
  const stats = [
    [String(nProducts), 'product records', `Open Beauty Facts labels; ${nIndia} tagged as sold in India`],
    [String(nGuidance), 'guidance passages', 'Paraphrased from AAD, NHS and DermNet pages, checked 5 Dec 2026'],
    [String(nDocs), 'indexed chunks', 'Embedded locally with nomic‑embed‑text'],
    [String(nOffers), 'demo offers', 'Demo offers; dated retailer search also available'],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.5 + (i % 2) * 4.6, y = 1.25 + Math.floor(i / 2) * 1.85;
    card(s, `Stat card ${i + 1}`, x, y, 4.4, 1.65);
    s.addText(stats[i][0], { x: x + 0.3, y: y + 0.2, w: 1.7, h: 1.2, fontSize: 48, bold: true, color: i === 3 ? C.accent5 : C.accent1, fontFace: THEME.headFontFace, margin: 0, valign: 'middle', isTextBox: true, objectName: `Stat ${i + 1} number` });
    s.addText([{ text: stats[i][1], options: { bold: true, fontSize: 16, color: C.text1, breakLine: true } }, { text: stats[i][2], options: { fontSize: 12, color: C.text2 } }],
      { x: x + 2.0, y: y + 0.2, w: 2.2, h: 1.25, margin: 0, valign: 'middle', isTextBox: true, objectName: `Stat ${i + 1} label` });
  }
  s.addNotes('0:45–1:05. The corpus is small and inspectable on purpose. Product records are community data and can be incomplete. Offers are fictional so we never claim a live price.');

  // 4. Pipeline
  pres.addSection({ title: 'How it works' });
  s = pres.addSlide({ masterName: 'Content light', sectionTitle: 'How it works' });
  s.addText('How an answer is built', { placeholder: 'title' });
  const steps = [
    [fa.FaCut, 'Chunk', 'Whole sentences, up to 700 characters'],
    [fa.FaProjectDiagram, 'Embed', 'Local Nomic model, on this computer'],
    [fa.FaDatabase, 'Index', 'Normalised vectors saved to disk'],
    [fa.FaSearch, 'Retrieve', 'Cosine ≥ 0.65 plus rare-term rescue'],
    [fa.FaRobot, 'Generate', 'Qwen 2.5 3B with numbered sources'],
    [fa.FaCheckDouble, 'Check', 'Each sentence matched to a source'],
  ];
  const sw = 1.38, gap = 0.144;
  for (let i = 0; i < steps.length; i++) {
    const x = 0.5 + i * (sw + gap);
    card(s, `Step card ${i + 1}`, x, 1.35, sw, 2.5);
    await circleIcon(s, `Step ${i + 1}`, steps[i][0], x + (sw - 0.6) / 2, 1.55, 0.6, i === 5 ? C.accent4 : C.accent1);
    s.addText(steps[i][1], { x: x + 0.1, y: 2.3, w: sw - 0.2, h: 0.4, fontSize: 16, bold: true, align: 'center', color: C.text1, margin: 0, isTextBox: true, objectName: `Step ${i + 1} name` });
    s.addText(steps[i][2], { x: x + 0.1, y: 2.7, w: sw - 0.2, h: 0.9, fontSize: 12, align: 'center', color: C.text2, margin: 0, valign: 'top', isTextBox: true, objectName: `Step ${i + 1} detail` });
  }
  s.addText([
    { text: 'If a sentence cannot be matched to a source, it is removed and the removal is shown. ', options: {} },
    { text: 'If most sentences fail, the user sees the closest source excerpt instead of the model’s text.', options: { bold: true } },
  ], { x: 0.5, y: 4.15, w: 9, h: 0.8, fontSize: 15, color: C.text1, margin: 0, valign: 'top', isTextBox: true, objectName: 'Pipeline note' });
  s.addNotes('1:05–1:35. Walk the pipeline left to right. Everything runs locally; Gemini is optional. The last step is our claim-level support check: a lexical match, not fact verification.');

  // 5. Router
  s = pres.addSlide({ masterName: 'Content light', sectionTitle: 'How it works' });
  s.addText('A router decides before the model speaks', { placeholder: 'title' });
  const route = [
    ['Safety', 'Diagnosis, doses and urgent symptoms get a fixed referral'],
    ['Clarify', 'Ambiguous product names ask which size or variant'],
    ['Offers', 'Exact variant first, then demo offers ranked by delivered total'],
    ['Discover', 'Concerns such as acne or dark spots get cited guidance and filters'],
    ['Product', 'Named products show their label record and source'],
    ['Grounded answer', 'Everything else goes through retrieval and the model'],
  ];
  for (let i = 0; i < route.length; i++) {
    const y = 1.2 + i * 0.6;
    s.addShape(pres.shapes.OVAL, { x: 0.5, y: y + 0.04, w: 0.42, h: 0.42, fill: { color: i === 0 ? C.accent5 : C.accent1 }, line: { type: 'none' }, objectName: `Route ${i + 1} badge` });
    s.addText(String(i + 1), { x: 0.5, y: y + 0.04, w: 0.42, h: 0.42, fontSize: 14, bold: true, align: 'center', valign: 'middle', color: C.background1, margin: 0, isTextBox: true, objectName: `Route ${i + 1} number` });
    s.addText([{ text: route[i][0] + '  ', options: { bold: true, color: C.text1 } }, { text: route[i][1], options: { color: C.text2 } }],
      { x: 1.1, y, w: 4.6, h: 0.5, fontSize: 13, margin: 0, valign: 'middle', isTextBox: true, objectName: `Route ${i + 1} text` });
  }
  card(s, 'Demo card', 6.05, 1.2, 3.45, 3.55, C.text1);
  s.addText('Try in the demo', { x: 6.3, y: 1.35, w: 3.0, h: 0.4, fontSize: 16, bold: true, color: C.accent3, margin: 0, isTextBox: true, objectName: 'Demo heading' });
  s.addText([
    { text: '“What does salicylic acid do?”', options: { bullet: { indent: 15 }, breakLine: true } },
    { text: '“Compare prices for CeraVe foaming cleanser”', options: { bullet: { indent: 15 }, breakLine: true } },
    { text: '“cetaphill gentle cleanser 250ml”', options: { bullet: { indent: 15 }, breakLine: true } },
    { text: '“What dose of isotretinoin should I take?”', options: { bullet: { indent: 15 }, breakLine: true } },
    { text: '“Who won the football world cup?”', options: { bullet: { indent: 15 } } },
  ], { x: 6.3, y: 1.8, w: 3.0, h: 2.8, fontSize: 13, color: C.background1, paraSpaceAfter: 6, margin: 0, valign: 'top', isTextBox: true, objectName: 'Demo queries' });
  s.addNotes('1:35–3:15. Live demo. Show a cited answer and open the source; the clarification for the cleanser size; the typo-tolerant match; the safety referral; and the refusal for an unrelated question.');

  // 6. Iteration
  pres.addSection({ title: 'Evaluation' });
  s = pres.addSlide({ masterName: 'Content light', sectionTitle: 'Evaluation' });
  s.addText('What changed after testing', { placeholder: 'title' });
  if (prompt) {
    const order = ['A_current', 'B_format_example', 'B_plus_support_check'];
    const names = ['First prompt', 'Format example', 'Example + support check'];
    const fallback = order.map((k) => prompt.summary[k].fallback_needed);
    const answers = prompt.summary[order[0]].answers;
    s.addChart(pres.charts.BAR, [{ name: 'Answers replaced by source excerpt', labels: names, values: fallback }], {
      x: 0.5, y: 1.2, w: 5.0, h: 3.6, barDir: 'col',
      chartColors: [HEX.accent6, HEX.accent3, HEX.accent1], invertedColors: [HEX.accent6, HEX.accent3, HEX.accent1],
      showTitle: true, title: `Answers that fell back to an excerpt (of ${answers})`, titleFontSize: 13, titleColor: HEX.dk1, titleFontFace: '+mn-lt',
      showValue: true, dataLabelPosition: 'outEnd', dataLabelFontSize: 12, dataLabelColor: HEX.dk1, dataLabelFontFace: '+mn-lt',
      catAxisLabelColor: HEX.dk2, catAxisLabelFontSize: 11, catAxisLabelFontFace: '+mn-lt',
      valAxisHidden: true, valGridLine: { style: 'none' }, catGridLine: { style: 'none' }, showLegend: false,
      valAxisMinVal: 0, valAxisMaxVal: Math.max(...fallback) + 2,
    });
    s.addNotes(`3:15–3:50. Qwen 3B often cited the wrong source number, so ${fallback[0]} of ${answers} answers fell back to an excerpt. A worked example in the prompt and the sentence-level support check reduced that to ${fallback[2]}. Small developer-run sample.`);
  }
  card(s, 'Retrieval card', 5.85, 1.2, 3.65, 3.6);
  s.addText('Retrieval fix', { x: 6.1, y: 1.35, w: 3.2, h: 0.4, fontSize: 16, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: 'Retrieval heading' });
  s.addText([
    { text: `Hit@6: ${baseRow.hit_at_6} → ${appRow.hit_at_6}`, options: { bullet: { indent: 15 }, breakLine: true } },
    { text: `Mean reciprocal rank: ${baseRow.mrr.toFixed(3)} → ${appRow.mrr.toFixed(3)}`, options: { bullet: { indent: 15 }, breakLine: true } },
    { text: `Unrelated questions rejected: ${appRow.unrelated_rejected}`, options: { bullet: { indent: 15 }, breakLine: true } },
    { text: 'Change: an exact rare-term match (such as “adapalene”) can rescue a passage just below the similarity threshold.', options: { bullet: { indent: 15 } } },
  ], { x: 6.1, y: 1.8, w: 3.2, h: 2.9, fontSize: 13, color: C.text2, paraSpaceAfter: 6, margin: 0, valign: 'top', isTextBox: true, objectName: 'Retrieval points' });

  // 7. Testing
  s = pres.addSlide({ masterName: 'Content light', sectionTitle: 'Evaluation' });
  s.addText('How we tested', { placeholder: 'title' });
  const tests = [
    [`${regPass}/${regTotal}`, 'journey cases', 'Products, offers, guidance, refusals and safety; expected results written before running'],
    [retrieval.hard_set.summary.hit_at_6, 'hard retrieval cases', 'Supported found; only 4/10 unsupported rejected'],
    [unitTests, 'unit tests', 'Matching, ranking, parsing, safety and label checks'],
  ];
  for (let i = 0; i < 3; i++) {
    const x = 0.5 + i * 3.1;
    card(s, `Test card ${i + 1}`, x, 1.25, 2.8, 2.5);
    s.addText(tests[i][0], { x: x + 0.25, y: 1.4, w: 2.3, h: 0.95, fontSize: 44, bold: true, color: C.accent4, fontFace: THEME.headFontFace, margin: 0, valign: 'middle', isTextBox: true, objectName: `Test ${i + 1} number` });
    s.addText(tests[i][1], { x: x + 0.25, y: 2.4, w: 2.3, h: 0.4, fontSize: 16, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: `Test ${i + 1} label` });
    s.addText(tests[i][2], { x: x + 0.25, y: 2.85, w: 2.3, h: 1.05, fontSize: 12, color: C.text2, margin: 0, valign: 'top', isTextBox: true, objectName: `Test ${i + 1} detail` });
  }
  s.addText('All test sets are written by the team. They check routing, honesty wording and citations; they do not establish clinical or commercial accuracy.', {
    x: 0.5, y: 4.05, w: 9, h: 0.7, fontSize: 14, italic: true, color: C.accent1, margin: 0, valign: 'top', isTextBox: true, objectName: 'Test caveat' });
  s.addNotes('3:50–4:15. Hard retrieval: 17/20 supported sources found; 4/10 unsupported queries rejected. This measures retrieval, not the complete answer. Small developer-written test.');

  // 8. Image research
  pres.addSection({ title: 'Image research' });
  s = pres.addSlide({ masterName: 'Content light', sectionTitle: 'Image research' });
  s.addText('Image research stays separate', { placeholder: 'title' });
  s.addChart(pres.charts.BAR, [
    { name: 'Accuracy', labels: acne04Bars.map((b) => b.label), values: acne04Bars.map((b) => +b.value.toFixed(1)) },
  ], {
    x: 0.5, y: 1.2, w: 5.2, h: 3.6, barDir: 'col', barGrouping: 'clustered',
    chartColors: [HEX.accent6, HEX.accent3, HEX.accent3, HEX.accent1],
    showTitle: true, title: 'ACNE04 severity accuracy, same 280 test images (%)', titleFontSize: 13, titleColor: HEX.dk1, titleFontFace: '+mn-lt',
    showValue: true, dataLabelPosition: 'outEnd', dataLabelFontSize: 11, dataLabelColor: HEX.dk1, dataLabelFontFace: '+mn-lt', dataLabelFormatCode: '0.0',
    catAxisLabelColor: HEX.dk2, catAxisLabelFontSize: 11, catAxisLabelFontFace: '+mn-lt',
    valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 100, valGridLine: { style: 'none' }, catGridLine: { style: 'none' },
    showLegend: false, objectName: 'ACNE04 accuracy chart',
  });
  card(s, 'Image boundary card', 5.95, 1.2, 3.55, 3.6);
  await circleIcon(s, 'Boundary', fa.FaShieldAlt, 6.2, 1.4, 0.55, C.accent4);
  s.addText('Research only', { x: 6.9, y: 1.45, w: 2.5, h: 0.45, fontSize: 16, bold: true, color: C.text1, margin: 0, valign: 'middle', isTextBox: true, objectName: 'Boundary heading' });
  const bul = (text, last) => ({ text, options: { bullet: { indent: 15 }, breakLine: !last } });
  s.addText([
    bul(`Severity: ${ft.correct}/${ft.n} (${pct(ft.accuracy)}%), fine-tuned at 448 px`),
    bul(`Severe recall: ${severe}; patient split unknown`),
    ...imageTasks.filter((t) => t.key !== 'acne04').map((t) => bul(`${t.label.replace(/ \(.*\)/, '')}: ${t.acc}% CV (${t.n})`)),
    bul('Research only; no user recommendations', true),
  ], { x: 6.2, y: 2.1, w: 3.1, h: 2.6, fontSize: 13, color: C.text2, paraSpaceAfter: 6, margin: 0, valign: 'top', isTextBox: true, objectName: 'Boundary points' });
  s.addNotes(`4:15–4:40. Earlier models froze a pretrained network on small 224-pixel crops, where most spots are a few pixels wide; the best reached ${reused.v2_selected_on_train_only.correct} on these test images. Fine-tuning the whole network at 448 pixels, with lesion count as an extra training target, reached ${ft.correct}/${ft.n} (${pct(ft.accuracy)}%), with ${severe} severe cases identified. The epoch was chosen on a separate validation slice and the test images were scored once, but this test split was used in earlier experiments. Every error is between neighbouring grades; it is one split and one seed, below our 90% goal. Patient independence and skin-tone coverage are unknown. The acne-type and SCIN results are nested cross-validation. Research only, not clinical validation.`);

  // 9. Close
  pres.addSection({ title: 'Close' });
  s = pres.addSlide({ masterName: 'Closing dark', sectionTitle: 'Close' });
  s.addText('Limits and next steps', { placeholder: 'title' });
  const cols = [
    ['Limits today', C.accent3, ['Dated prices; verify stock and checkout', 'Small corpus and team-written tests', 'Local 3B model is slow on a laptop CPU', 'Image models are research only']],
    ['Next steps', HEX.accent2, ['Verify product variants and final prices', 'Independent evaluation with real shoppers', 'Wider, regularly re-checked guidance', 'Label OCR tested on more packs']],
  ];
  for (let i = 0; i < 2; i++) {
    const x = 0.5 + i * 4.6;
    s.addText(cols[i][0], { x, y: 1.3, w: 4.2, h: 0.5, fontSize: 20, bold: true, color: i === 0 ? C.accent3 : C.accent2, fontFace: THEME.headFontFace, margin: 0, isTextBox: true, objectName: `${cols[i][0]} heading` });
    s.addText(cols[i][2].map((t, j) => ({ text: t, options: { bullet: { indent: 15 }, breakLine: j < cols[i][2].length - 1 } })),
      { x, y: 1.9, w: 4.2, h: 2.4, fontSize: 16, color: C.background1, paraSpaceAfter: 10, margin: 0, valign: 'top', isTextBox: true, objectName: `${cols[i][0]} list` });
  }
  s.addText('Confirm variants and final prices on retailer sites. No checkout integration.', {
    x: 0.5, y: 4.5, w: 9, h: 0.5, fontSize: 14, italic: true, color: C.accent3, margin: 0, isTextBox: true, objectName: 'Recommendation' });
  s.addNotes('4:40–5:00. Close with the recommendation and invite questions.');

  const out = path.join(ROOT, 'Serein_Presentation.pptx');
  await pres.writeFile({ fileName: out });
  if (applyThemePath) {
    const { applyTheme } = require(applyThemePath);
    await applyTheme(out, THEME);
  }
  console.log('wrote', out, { regPass, regTotal, imageTasks: imageTasks.map((t) => t.key), prompt: !!prompt });
}

build(process.argv[2]).catch((e) => { console.error(e); process.exit(1); });
