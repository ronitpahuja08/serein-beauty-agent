# Serein classroom demo

Open [the classroom demo](https://serein-beauty-agent.vercel.app/?demo=1). Attach the original acne or hairline sample as a face photo and tick the sample checkbox. The browser selects the corresponding prepared scenario from the file hash. The walkthrough runs on the device and does not call the chat API. The shortcut cards, camera and label tools are also available for regular live requests. Browser chat memory on this route is separate from the regular app.

## 60–90 second walkthrough

1. **Introduce the demo.** “This is a scripted shopping scenario. We’ll show how Serein goes from a photo and a stated concern to a product you can actually open.”
2. **Start chatting.** Enter your profile, click **Start chatting**, attach the original `acne.jpeg`, then tick **Use this sample photo in the walkthrough on this device**.
3. **Send the opening prompt.** “Can you help me choose a face wash for the breakouts in this photo?” The demo opens the sample photo and prepares the follow-up questions. Moderate breakouts and oily skin are details supplied by the scenario.
4. **Answer the four questions in order.**

   | Question | Type |
   |---|---|
   | Budget | `₹1,500` |
   | Brand | `No preference` |
   | Sensitivity | `No` |
   | Current acne treatment or exfoliant | `No` |

5. **Show the result.** “Serein explains why the cleanser matched and what its ingredients do. In the saved comparison for the same 236 ml pack, Nykaa was ₹1,104 and Tira was ₹1,125. Nykaa was ₹21 cheaper before delivery.” Expand **Sources** and open either product page. The retailer sets the current price and stock.

## Rehearsal and backup

- Choose **New chat** to replay the demo. Use the same original JPEG and answers.
- Load the demo page and open the retailer links in advance. Keep a screenshot of the result in case the classroom connection is unavailable.
- To run the entire scripted chat offline, start `python -m http.server 8673 --bind 127.0.0.1 --directory public` from the repository and open `http://127.0.0.1:8673/?demo=1`. This serves the same frontend from the laptop. Opening retailer links still requires internet.
- Use [the normal Serein link](https://serein-beauty-agent.vercel.app/) if you want to demonstrate live recommendations or price lookup separately.

## Demo 2 · Receding hairline

1. Choose **New chat**, attach the original classroom hairline JPEG, and tick **Use this sample photo in the walkthrough on this device**.
2. Send **“I’m struggling with a receding hairline.”**
3. Answer **`About six months`**, **`Gradually`**, **`No`**, then **`Treatment options`**.
4. Explain the result. “Serein shows a product containing minoxidil, Cipla Tugain 5%, and links to its product details. It also explains why the receding hairline matters. Whether minoxidil makes sense depends on the cause and pattern, so the next step is to ask a dermatologist.”
