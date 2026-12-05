# Serein classroom demo

Open [the classroom demo](https://serein-beauty-agent.vercel.app/?demo=1). Keep the original `acne.jpeg` in Downloads. The classroom route checks the original file in the browser and uses a scripted scenario. It needs no Gemini or TinyFish calls once the page has loaded. The photo stays on the device.

## 60–90 second walkthrough

1. **Introduce the demo.** “This is a scripted shopping scenario. We’ll show how Serein goes from a photo and a stated concern to a product you can actually open.”
2. **Start chatting.** Enter a name, click **Start chatting**, then attach the original `acne.jpeg`.
3. **Send the opening prompt.** “Can you help me choose a face wash for the breakouts in this photo?” Let the audience see **Loading demo scenario…**. Point out that moderate breakouts and oily skin are details supplied by the scenario.
4. **Answer the four questions in order.**

   | Question | Type |
   |---|---|
   | Budget | `₹1,500` |
   | Brand | `No preference` |
   | Sensitivity | `No` |
   | Current acne treatment or exfoliant | `No` |

5. **Show the result.** “Serein explains what it looked for, gives the exact product and pack size, and shows why the saved price fits this budget.” Expand **Sources**, then open the **236 ml product on Tira**. The displayed ₹1,187 is a rehearsal price before delivery. The retailer sets the current price and stock.

## Rehearsal and backup

- Choose **New chat** to replay the demo. Use the same original JPEG and answers.
- Load the demo page and open the Tira link in advance. Keep a screenshot of the final shortlist and storefront in case the classroom connection is unavailable.
- To run the entire scripted chat offline, start `python -m http.server 8673 --bind 127.0.0.1 --directory public` from the repository and open `http://127.0.0.1:8673/?demo=1`. This serves the same frontend from the laptop. Opening Tira still requires internet.
- Use [the normal Serein link](https://serein-beauty-agent.vercel.app/) if you want to demonstrate live recommendations or price lookup separately.
