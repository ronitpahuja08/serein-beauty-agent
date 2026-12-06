(() => {
  const imageHash = '6a8104bb51bb0f8c5c96b1924d1a9edfd92b40f0ff49e80f9b2d839c9ab46001';
  async function matches(file) {
    if (!globalThis.crypto?.subtle) return false;
    const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer()));
    return Array.from(bytes,byte=>byte.toString(16).padStart(2,'0')).join('') === imageHash;
  }
  window.sereinClassPhotoMatches = matches;
  if (new URLSearchParams(location.search).get('demo') !== '1') return;
  const nykaa = {price:1104, url:'https://www.nykaa.com/cerave-blemish-control-cleanser-with-2percent-salicylic-acid-niacinamide-for-acne-prone-skin/p/25251981?ptype=product&redirectpath=slug&skuId=20826333'};
  const tira = {price:1125, url:'https://www.tirabeauty.com/product/cerave-blemish-control-cleanser-with-2-salicylic-acid-236-ml-8780268'};
  const formula = 'https://www.ceraveindia.com/ceramides-skin-care/cleansers/blemish-control-cleanser';
  const guidance = 'https://www.aad.org/public/diseases/acne/derm-treat/treat';
  const rupees = amount => '₹' + amount.toLocaleString('en-IN');
  let step, answers;

  function reset() {
    step = 'photo';
    answers = {};
  }

  const reply = (text, sources = []) => ({text, sources});
  function pacing(matched) {
    if (matched) return [['Opening the sample photo…', 1000], ['Preparing follow-up questions…', 850]];
    if (step === 'routine') return [['Reviewing your preferences…', 1000], ['Checking the ingredient match…', 1100], ['Comparing the saved 236 ml offers…', 1450]];
    return [['Reviewing your answer…', 800]];
  }

  function advance(message, matched) {
    if (matched) {
      reset();
      step = 'budget';
      return reply('**Classroom scenario**\nThe sample photo shows visible redness and bumps. In this scripted case, the shopper reports moderate breakouts and oily skin. Those details are supplied by the scenario.\n\nSalicylic acid is one ingredient we can look for on the label. [Acne guidance from the AAD](' + guidance + ')\n\n**1 of 4** · What’s the most you want to spend on a face wash?');
    }
    const text = message.trim().toLowerCase();
    if (step === 'photo') return reply('Attach the original classroom JPEG, then press Send. The demo runs on this device.');
    if (step === 'budget') {
      const amount = text.replace(/,/g,'').match(/\b\d{2,6}\b/);
      if (!amount) return reply('**1 of 4** · Enter a budget in rupees, such as ₹1,500.');
      answers.budget = Number(amount[0]);
      step = 'brand';
      return reply('**2 of 4** · Any brand you prefer? You can say “no preference”.');
    }
    if (step === 'brand') {
      answers.brand = text;
      step = 'sensitivity';
      return reply('**3 of 4** · Does your skin usually sting or feel irritated after an exfoliating cleanser?');
    }
    if (step === 'sensitivity') {
      answers.sensitivity = text;
      step = 'routine';
      return reply('**4 of 4** · Are you already using an acne treatment or an exfoliating product?');
    }
    if (step === 'complete') return reply('Choose **New chat** and attach the demo JPEG to replay the classroom scenario.');
    const isNo = answer => /^(?:no(?:pe)?|none)\b/.test(answer);
    const brandMatches = /^(?:cerave|no preference|no|none|any(?: brand)?)[.! ]*$/.test(answers.brand);
    if (!brandMatches || !isNo(answers.sensitivity) || !isNo(text)) {
      step = 'complete';
      return reply('This classroom example has one saved match. Your answers fall outside that example. Use the live shopping chat for other brands, or check with a pharmacist or dermatologist if your skin reacts to products or you already use acne treatment.');
    }
    if (answers.budget < nykaa.price) {
      step = 'budget';
      return reply('The lowest saved item price was ' + rupees(nykaa.price) + ' before delivery. I don’t have a saved match within that budget. Enter another budget to continue the demo.');
    }
    step = 'complete';
    const budgetNote = answers.budget < tira.price ? 'The Tira item price exceeds your budget. ' : '';
    return reply([
      '**Demo pick · CeraVe Blemish Control Cleanser, 236 ml**',
      '**Why this matches**\nYou asked for a face wash for breakouts, said exfoliating cleansers don’t usually irritate your skin, and said you aren’t already using an acne treatment or exfoliant. That’s why I included a wash with salicylic acid in this example.',
      '**What the ingredients do**\n• **2% salicylic acid** helps exfoliate and clear clogged pores. [1]\n• **Niacinamide** may help soothe skin. **Ceramides** help support the skin barrier. [2]',
      '**Saved price comparison · same 236 ml pack**\n• [Nykaa · ' + rupees(nykaa.price) + '](' + nykaa.url + ')\n• [Tira · ' + rupees(tira.price) + '](' + tira.url + ')',
      'Nykaa was **' + rupees(tira.price - nykaa.price) + ' cheaper** in this comparison and fits your ' + rupees(answers.budget) + ' item budget. ' + budgetNote + 'Prices exclude delivery. Check the retailer for today’s price and stock.',
    ].join('\n\n'), [
      {title:'American Academy of Dermatology · Acne guidance',url:guidance},
      {title:'CeraVe India · Ingredient list and formula',url:formula},
      {title:'Nykaa · 236 ml listing',url:nykaa.url},
      {title:'Tira · 236 ml listing',url:tira.url},
    ]);
  }

  reset();
  window.sereinDemo = {reset, advance, matches, pacing};
})();
