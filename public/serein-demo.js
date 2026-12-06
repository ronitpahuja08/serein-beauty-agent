(() => {
  const imageHash = '6a8104bb51bb0f8c5c96b1924d1a9edfd92b40f0ff49e80f9b2d839c9ab46001';
  async function matches(file) {
    if (!globalThis.crypto?.subtle) return false;
    const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer()));
    return Array.from(bytes,byte=>byte.toString(16).padStart(2,'0')).join('') === imageHash;
  }
  window.sereinClassPhotoMatches = matches;
  if (new URLSearchParams(location.search).get('demo') !== '1') return;
  const price = 1187;
  const product = 'https://www.tirabeauty.com/product/cerave-blemish-control-cleanser-with-2-salicylic-acid-236-ml-8780268';
  const guidance = 'https://www.aad.org/public/diseases/acne/derm-treat/treat';
  let step, answers;

  function reset() {
    step = 'photo';
    answers = {};
  }

  const reply = (text, sources = []) => ({text, sources});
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
    if (answers.budget < price) {
      step = 'budget';
      return reply('The example item was ₹1,187 before delivery when checked. I don’t have a saved match within that budget. Enter another budget to continue the demo.');
    }
    step = 'complete';
    return reply('**Demo pick · CeraVe Blemish Control Cleanser, 236 ml**\nThe retailer lists 2% salicylic acid. The example item price of ₹1,187 fits your ₹' +
      answers.budget.toLocaleString('en-IN') + ' budget before delivery. Check the retailer for today’s price and stock.\n\n' +
      '[Open the exact 236 ml product on Tira](' + product + ')', [
        {title:'American Academy of Dermatology · Acne guidance',url:guidance},
        {title:'Tira · Product and size',url:product},
      ]);
  }

  reset();
  window.sereinDemo = {reset, advance, matches};
})();
