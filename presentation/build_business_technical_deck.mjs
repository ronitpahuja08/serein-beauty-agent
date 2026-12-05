import fs from 'node:fs/promises';
import { Presentation, PresentationFile } from '@oai/artifact-tool';

const OUT='outputs/beauty-agent/Serein_Business_Technical_Deck.pptx';
const PREVIEW='work/serein_pitch'; await fs.mkdir(PREVIEW,{recursive:true});
const deck=Presentation.create({slideSize:{width:1280,height:720}});
const C={bg:'#F6F6F0', ink:'#193B30',muted:'#52665B',green:'#C8DFCE',line:'#D4E0D5',white:'#FFFFFF',accent:'#D97D5B',dark:'#102C24'};
function shape(s, name, text,x,y,w,h,size=22, opts={}){
 const a=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
 a.text=text; a.text.style={fontFamily:'Arial',fontSize:`${size}pt`,color:opts.color||C.ink,bold:!!opts.bold,verticalAlignment:'middle'};return a;
}
function rect(s,name,x,y,w,h,fill,stroke='none') {return s.shapes.add({name,geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:stroke,width:stroke==='none'?0:1}})}
function slide(title,kicker='SEREIN  /  BUSINESS + TECHNOLOGY',dark=false){
 const s=deck.slides.add();s.background.fill=dark?C.dark:C.bg;
 shape(s,'section',kicker,64,30,1080,25,10,{color:dark?'#A8C9B6':C.muted,bold:true});
 shape(s,'title',title,64,72,1150,75,31,{bold:true,color:dark?C.white:C.ink});
 rect(s,'rule',64,158,1150,2,dark?'#49675A':C.line);
 shape(s,'slide number',String(deck.slides.items.length).padStart(2,'0'),1170,675,50,25,10,{color:dark?'#A8C9B6':C.muted});
 return s;
}
function panel(s,x,y,w,h,heading,body,emph=false){
 rect(s,'panel',x,y,w,h,emph?C.green:C.white,C.line);
 shape(s,'panel heading',heading,x+22,y+18,w-44,40,18,{bold:true});
 shape(s,'panel text',body,x+22,y+67,w-44,h-82,15,{color:C.muted});
}
function note(s,t){s.speakerNotes.text=t;}

let s=deck.slides.add();s.background.fill=C.dark;
shape(s,'brand','SEREIN',68,65,500,32,13,{color:'#A8C9B6',bold:true});
shape(s,'cover title','Beauty shopping,\nwith evidence.',68,170,760,180,48,{bold:true,color:C.white});
shape(s,'cover subtitle','One assistant for product understanding,\nretailer comparison and sourced answers.',72,385,710,95,22,{color:'#C8DFCE'});
rect(s,'accent',950,0,330,720,'#B6D1BD');shape(s,'side message','THE QUESTION\n\nWhat should I buy,\nand what can I trust?',982,205,235,210,20,{bold:true});
note(s,'Opening. Five-minute group presentation. Serein is an educational beauty-shopping prototype, not a medical diagnostic service.');

s=slide('The business problem: too much friction');
panel(s,64,195,355,365,'01  Discovery','Shoppers face unfamiliar ingredients, conflicting claims and too many possible products.');
panel(s,462,195,355,365,'02  Comparison','The same name can refer to a different pack or formulation; prices and delivery vary by store.');
panel(s,860,195,355,365,'03  Trust','A convincing answer may lack a source or rely on incomplete product information.');
shape(s,'takeaway','TARGET USER  ·  A beauty shopper in India seeking clarity before buying',64,595,1120,45,17,{bold:true});
note(s,'These are problem hypotheses informed by the team’s project framing, not claims backed by a customer survey. User interviews are a next step.');

s=slide('The product: an independent shopping assistant');
panel(s,64,195,550,360,'Two entry points','KNOW THE PRODUCT\nName a brand, product and size. Clarify the variant, then inspect retailer observations.\n\nNEED GUIDANCE\nState a concern or ask about ingredients; get sourced information and relevant catalogue options.',true);
panel(s,655,195,560,360,'Business proposition','SINGLE EXPERIENCE\nCombine discovery, label understanding and price exploration.\n\nPOTENTIAL REVENUE\nAffiliate referrals or retail partnerships are hypotheses; no revenue or conversion has been measured.');
shape(s,'boundary','Today: no automated purchase; compare observed item prices only after confirming the exact pack.',64,600,1120,38,15,{bold:true});
note(s,'Business case: platform-independent discovery and comparisons. Affiliate income is a potential model, not implemented Serein revenue. The price provider may use affiliate redirect links.');

s=slide('What data do we have—and where from?');
panel(s,64,195,354,350,'207 products','Open Beauty Facts search across 20 brands. Barcode, name, size, ingredients and source URL.\n\n72 are tagged as sold in India; this is not verified availability.');
panel(s,464,195,354,350,'21 guidance passages','Paraphrased, attributed educational content from AAD, NHS and DermNet.\n\nTopics include acne, sensitive skin, sunscreen and dandruff.');
panel(s,864,195,351,350,'Retail observations','PriceInIndia provides dated third-party search results. Rewalto sample observations are historical; its keyed search is untested.');
shape(s,'data caveat','Catalogue is a snapshot, not the entire beauty market. Product labels and retailer details can be incomplete or stale.',64,590,1120,50,15,{bold:true});
note(s,'Acquisition: fetch_products.py searches 20 brands, requests up to 50 records per brand, requires name, barcode, brand and ingredients, deduplicates by barcode; extra Indian brands require an India tag. Guidance was paraphrased and records links and checked dates. Check reuse rights.');

s=slide('System architecture: two paths, one interface');
panel(s,64,190,355,355,'1  User + router','Streamlit captures the message. assistant.py applies safety and intent rules, resolves product variants and carries clarification state.');
panel(s,463,190,355,355,'2  Evidence and actions','RAG path: retrieve relevant passages. Structured path: product facts, alternatives and ingredient checks. Separate page: retailer observations.');
panel(s,861,190,355,355,'3  Response + sources','Generate from retrieved context, check citation support and show sources or a refusal. Unknown prices and incomplete labels remain explicit.');
shape(s,'architecture line','Streamlit  →  assistant.py  →  backend.py / catalog.py / price adapters  →  answer + evidence',64,590,1120,44,16,{bold:true});
note(s,'The conversational price handler uses demo offers; recent third-party prices are on the separate Compare offers page. Image research is isolated and not an input into recommendations.');

s=slide('RAG: how the evidence reaches an answer');
panel(s,64,190,355,365,'01  Prepare','Guidance: sentence-packed up to 700 characters with one-sentence overlap. Product text: 700 characters, 100 overlap.\n\n330 indexed chunks.');
panel(s,463,190,355,365,'02  Encode + find','nomic-embed-text via local Ollama embeds document chunks and the question. Normalized vectors are cached in a local NumPy index.\n\nCosine similarity returns up to six.');
panel(s,861,190,355,365,'03  Answer + check','Qwen 2.5 3B uses numbered context; Gemini is optional. Citation checks remove unsupported sentences or fall back to an excerpt.');
shape(s,'rag caveat','Relevance floor 0.65; rare exact terms may pass a lower floor. A citation is not proof of correctness.',64,590,1120,46,15,{bold:true});
note(s,'Details: query and document prefixes differ. Normalized vectors use cosine dot product; optional kind boost 0.03, rare lexical boost 0.05, floor margin 0.08. Data digest invalidates the local index after source or model changes. Gemini was not live-tested.');

s=slide('What if a product is not in the 207?');
panel(s,64,195,550,355,'What works today','CATALOGUE + RAG\nIf a product is absent, the local catalogue cannot supply a verified ingredient record. It may ask for clarification or fail to find a match.\n\nRETAIL SEARCH\nThe separate price page can search outside the 207; results still need variant verification.',true);
panel(s,655,195,560,355,'How we grow coverage','1  Expand and refresh Open Beauty Facts records.\n\n2  Add permitted, attributed manufacturer or merchant feeds.\n\n3  Match exact identifiers and variants before using new data.\n\n4  Mark unknowns and rebuild the index safely.');
shape(s,'scope','Planned coverage expansion is not built yet. No claim of complete product coverage.',64,590,1120,45,15,{bold:true});
note(s,'This limitation is material. The retailer search is independent of the local catalogue and returns search matches, not guaranteed identical SKUs. We should improve the chat fallback to link to that search and allow sourced expansion; no automatic data ingestion exists today.');

s=slide('Demo: show evidence and the shopping journey');
panel(s,64,195,550,350,'A  Ask + verify','Ask: “What does salicylic acid do?”\n\nShow the retrieved source and explain how the answer is grounded.\n\nTry an unsupported question and show the response.');
panel(s,655,195,560,350,'B  Compare + qualify','Open Compare offers → Recent retailer search.\n\nOpen listings, check the exact size and formulation, then confirm matching items.\n\nShow observation time and unknown delivery.');
shape(s,'backup','Keep the app running on the presentation device. Screenshots provide a backup if the provider is unavailable.',64,590,1120,45,15,{bold:true});
note(s,'Suggested timing: 1 minute 15 seconds. Avoid claiming that an unknown product can be fully analysed or that item price is the final checkout cost.');

s=slide('What testing revealed');
panel(s,64,195,355,345,'RAG retrieval','Original developer-written set: 28/28 at app settings.\n\nHard set: 17/20 supported queries found; only 4/10 unsupported rejected at retrieval.');
panel(s,463,195,355,345,'Product + app','59 unit tests passed; 37/37 recorded earlier journey cases. Tests are developer-written, not a real-user or clinical evaluation.');
panel(s,861,195,355,345,'Image research','Fine-tuned ConvNeXt: 225/280 (80.4%) on a previously used acne-severity test. Severe recall: 18/35. Research only.');
shape(s,'testing takeaway','Near-scope questions and Hinglish reveal retrieval failures. Next: answerability checks and independent questions.',64,590,1120,45,15,{bold:true});
note(s,'The hard retrieval score measures retrieved evidence, not whether the complete assistant gave a safe final response. Image patient independence and skin-tone coverage are unverified; weights are not in the repository.');

s=slide('Roadmap: make the idea viable', 'SEREIN  /  BUSINESS + TECHNOLOGY',true);
panel(s,64,195,355,330,'01  Product breadth','Expand the sourced catalogue; identify missing items and route users to search without inventing label facts.',true);
panel(s,463,195,355,330,'02  Trustworthy commerce','Improve variant matching, freshness and delivery-cost handling; verify commercial data permissions.');
panel(s,861,195,355,330,'03  Validate demand','Test with shoppers; measure search success and conversion before choosing a revenue model.');
shape(s,'closing','Serein’s value is a clearer decision, backed by evidence.',64,590,1100,50,23,{bold:true,color:C.white});
note(s,'Close: concrete milestones and business hypotheses, not claims of traction. Image research needs independent, patient-separated validation before any real-world use.');

const appendix=[
 ['Appendix  |  Data preparation','Open Beauty Facts → fields requested → require name, barcode, brand and ingredient text → filter relevant brands → deduplicate by barcode → store source URL and date.\n\nGuidance is sourced and paraphrased, with publisher, topic and checked date. Products: 700-character chunks / 100 overlap. Guidance: sentence chunks ≤700 / one-sentence overlap.'],
 ['Appendix  |  Index and retrieval','Each document is embedded with Ollama nomic-embed-text using a search_document prefix. Vectors are L2-normalised and stored in data/index.npz with a content digest.\n\nThe query is embedded with search_query. Cosine scores rank passages; top-k is 6. Kind boost = 0.03. Rare exact terms receive 0.05 boost and a floor of 0.57 instead of 0.65.'],
 ['Appendix  |  Generation and grounding','A compact system prompt tells the model to use only numbered sources, treat source text as data and avoid unsupported claims.\n\nQwen 2.5 3B runs locally; Gemini is optional. Citation formatting is normalised. Sentence-level lexical support checks filter unsupported statements; missing evidence or failed checks can trigger a refusal or source excerpt.'],
 ['Appendix  |  Price comparison boundaries','PriceInIndia search is a separate, keyless third-party integration. Results contain retailer, item price, stock flag and observation time.\n\nA user selects listings and confirms same product; obvious size, strength or bundle conflicts trigger warnings. Only recent in-stock INR observations are ranked. Delivery and actual checkout totals remain unknown.'],
 ['Appendix  |  Evaluation and failure analysis','Chunk sweep: 4 sizes × 3 overlaps × 3 top-k values. Current 700 / 1 / 6 ties for best on a small developer set; not an independent benchmark.\n\nHard set: 17/20 supported source hits; only 4/10 unsupported rejected. Hinglish and near-scope questions are failures. The answerability layer needs further work.'],
 ['Appendix  |  Image experiments','ACNE04: fine-tuned ConvNeXt-T at 448 px, one seed; validation-selected epoch, then 225/280 on previously used test images. Exact train/test hash duplicates removed. Grade 2 recall 18/35.\n\nPatient independence, skin tone and healthy-skin coverage are unknown. No weights are included in the repo; model is not connected to user advice.'],
 ['Appendix  |  Submission and pitch timing','0:00–0:35 problem + target user. 0:35–1:10 data and limitations. 1:10–2:20 architecture and RAG. 2:20–3:35 live demo. 3:35–4:30 tests and failures. 4:30–5:00 roadmap and business hypothesis.\n\nBrief requires case: problem evidence, prompt iteration, reasoning and alternatives, AI errors, final recommendation. Bring a working device and backup.']
];
for(const [t,body] of appendix){s=slide(t,'SEREIN  /  TECHNICAL BACKUP');panel(s,64,195,1150,385,'DETAILS',body,true);note(s,'Backup slide for faculty questions. Not part of the five-minute core presentation.');}

await (await PresentationFile.exportPptx(deck)).save(OUT);
console.log(`Created ${OUT} with ${deck.slides.items.length} slides`);
try {const png=await deck.export({slide:deck.slides.items[0],format:'png',scale:.5});await fs.writeFile(`${PREVIEW}/cover.png`,new Uint8Array(await png.arrayBuffer()));console.log('Cover rendered');} catch(e){console.error('Preview unavailable:',e.message);}
