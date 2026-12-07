(() => {
  const samples = new Map([
    ['6a8104bb51bb0f8c5c96b1924d1a9edfd92b40f0ff49e80f9b2d839c9ab46001','acne'],
    ['0a92672f14e4f77b08a5b5ed4918344bc08cd1cc816acfea8455fbea5d6ff407','hairline'],
  ]);
  async function matches(file) {
    if (!globalThis.crypto?.subtle) return null;
    const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer()));
    const fingerprint = Array.from(bytes,byte=>byte.toString(16).padStart(2,'0')).join('');
    return samples.get(fingerprint) ?? null;
  }
  window.sereinClassPhotoMatches = matches;
  if (new URLSearchParams(location.search).get('demo') !== '1') return;
  const nykaa = {price:1104, url:'https://www.nykaa.com/cerave-blemish-control-cleanser-with-2percent-salicylic-acid-niacinamide-for-acne-prone-skin/p/25251981?ptype=product&redirectpath=slug&skuId=20826333'};
  const tira = {price:1125, url:'https://www.tirabeauty.com/product/cerave-blemish-control-cleanser-with-2-salicylic-acid-236-ml-8780268'};
  const formula = 'https://www.ceraveindia.com/ceramides-skin-care/cleansers/blemish-control-cleanser';
  const guidance = 'https://www.aad.org/public/diseases/acne/derm-treat/treat';
  const hairSources = [
    {title:'American Academy of Dermatology · Hair loss evaluation',url:'https://www.aad.org/public/diseases/hair-loss/treatment/diagnosis-treat'},
    {title:'American Academy of Dermatology · Hair loss signs',url:'https://www.aad.org/public/diseases/hair-loss/insider/begin'},
    {title:'Toppik · Keratin fiber product information',url:'https://www.toppik.com/products/hair-building-fibers'},
    {title:'Myntra · Dark Brown, 12 g',url:'https://www.myntra.com/hair-colour/toppik/toppik-hair-building-fibers---12-g---dark-brown/36350891/buy'},
    {title:'PharmEasy · Dark Brown, 12 g',url:'https://pharmeasy.in/health-care/products/toppik-hair-building-fibers-dark-brown-12-12-gm-3635013'},
  ];
  const hairQuestions = [
    'When did you first notice the hairline changing?',
    'Has it changed gradually, or did it happen suddenly or in patches?',
    'Have you noticed any scalp itching, soreness, redness or scaling?',
    'Would you like help understanding the change, or would you also like a temporary coverage option?',
  ];
  const rupees = amount => '₹' + amount.toLocaleString('en-IN');
  const isNo = answer => /^(?:no(?:pe)?|none)\b/.test(answer);
  let step, answers, hairAnswers;

  function reset() {
    step = 'photo';
    answers = {};
    hairAnswers = [];
  }

  const reply = (text, sources = []) => ({text, sources});
  const hairQuestion = () => `**${hairAnswers.length+1} of ${hairQuestions.length}** · ${hairQuestions[hairAnswers.length]}`;
  function pacing(matched) {
    if (matched) return [['Opening the sample photo…', 1000], ['Preparing follow-up questions…', 850]];
    if (step === 'hairline' && hairAnswers.length === hairQuestions.length-1) {
      return [['Putting your answers together…', 1000], ['Reviewing the guidance…', 1100], ['Preparing the next steps…', 1450]];
    }
    if (step === 'routine') return [['Reviewing your preferences…', 1000], ['Checking the ingredient match…', 1100], ['Comparing the saved 236 ml offers…', 1450]];
    return [['Reviewing your answer…', 800]];
  }

  function advance(message, matched) {
    if (matched) {
      reset();
      if (matched === 'hairline') {
        step = 'hairline';
        return reply('**Classroom example · Hairline concern**\nI’ll use your description of the hairline change. A single photo can’t establish why it is happening.\n\n'+hairQuestion());
      }
      step = 'budget';
      return reply('**Classroom scenario**\nThe sample photo shows visible redness and bumps. In this scripted case, the shopper reports moderate breakouts and oily skin. Those details are supplied by the scenario.\n\nSalicylic acid is one ingredient we can look for on the label. [Acne guidance from the AAD](' + guidance + ')\n\n**1 of 4** · What’s the most you want to spend on a face wash?');
    }
    const text = message.trim().toLowerCase();
    if (step === 'hairline') return hairlineReply(text);
    if (step === 'photo') return reply('Attach an original classroom JPEG, then press Send. The demo runs on this device.');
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

  function hairlineReply(text) {
    hairAnswers.push(text);
    if (hairAnswers.length < hairQuestions.length) return reply(hairQuestion());
    step = 'complete';
    const [, pattern, symptoms, goal] = hairAnswers;
    const suddenOrPatchy = /\b(?:sudden(?:ly)?|patch(?:es|y)?|clumps?|rapid(?:ly)?)\b/.test(pattern);
    const gradual = /\b(?:gradual(?:ly)?|slow(?:ly)?|over time)\b/.test(pattern) && !suddenOrPatchy;
    const scalpSymptoms = !/^(?:no(?:pe)?|none|no symptoms)[.! ]*$/.test(symptoms);
    const coverage = /\b(?:coverage|cover|hide|conceal|cosmetic|both)\b/.test(goal)
      && !/\b(?:no|not|without)\b/.test(goal);
    const summary = gradual && !scalpSymptoms
      ? 'You described a gradual change and no scalp symptoms. The next step is a dermatologist appointment to check what is driving the change. Bring your timeline and, if you have them, older photos taken from the same angle. [1]'
      : 'A dermatologist can examine your scalp and use your timeline to work out what might be causing the change. If the loss is sudden, patchy, or comes with new scalp symptoms, arrange an assessment promptly. [1] [2]';
    const sections = ['**What I’d do next**',summary];
    if (coverage && gradual && !scalpSymptoms) {
      sections.push(
        '**Temporary coverage option**\nToppik Hair Building Fibers, Dark Brown, 12 g is one example if that shade matches your hair. Coloured keratin fibres cling to existing strands to make thinning areas look fuller. The effect is cosmetic and washes out. [3]',
        '**Saved comparison · same shade and 12 g pack**\n• [Myntra · ₹2,399]('+hairSources[3].url+') · Check delivery and stock for your PIN code.\n• [PharmEasy · ₹2,200]('+hairSources[4].url+') · Listed as out of stock in the saved comparison.\n\nPharmEasy was ₹199 cheaper on the listing. Check current price, stock and delivery before buying.'
      );
      return reply(sections.join('\n\n'),hairSources);
    }
    return reply(sections.join('\n\n'),hairSources.slice(0,2));
  }

  reset();
  window.sereinDemo = {reset, advance, matches, pacing};
})();
