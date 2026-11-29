# Klasora demo video script

**Length:** about 2 minutes 50 seconds · **Narrator:** one team member · **Recording:** screen capture of
https://klasora.streamlit.app at 1440×900, dark theme, browser zoom 100%, sidebar open, guided tour skipped.

**Before recording**
- Open the app once and wait for it to wake up (Streamlit Cloud sleeps when idle).
- Start on the Home page, Nigeria selected, Geography "Primary · states".
- Close other tabs and notifications. Speak slowly; pause one second after each click.

**Size limit (under 10 MB):** record at 1280×720 or 1440×900, then compress, for example:
`ffmpeg -i raw.mov -vf "scale=1280:-2,fps=24" -c:v libx264 -crf 30 -preset slow -c:a aac -b:a 64k klasora_demo.mp4`
At about 3 minutes this lands around 6–9 MB. If it is over 10 MB, raise `-crf` to 32.

---

| # | Time | Screen (what to do) | Narration (what to say) |
|---|---|---|---|
| 1 | 0:00–0:15 | **Home.** Hero heading, then scroll slowly to the pressure map. | “Nigeria has almost nine million primary-age children out of school, and a shortage of nearly 195,000 teachers. Klasora helps education planners put teachers, classrooms and materials where children need them most. Every number comes from real, cited data.” |
| 2 | 0:15–0:35 | **Global Lens.** Show the four headline cards, then the out-of-school-by-region chart; hover Sub-Saharan Africa. Scroll to the world map. | “We start with the four datasets the track provided. Worldwide, out-of-school numbers fell 31 percent since 1990, but have barely moved since 2015. What remains is concentrated: Sub-Saharan Africa now holds 40 percent. Spreading resources evenly no longer works. We need targeting.” |
| 3 | 0:35–0:55 | **Command Centre.** Map on Learners/teacher; hover Katsina, then a southern teal state. Point at the Priority insight card. | “Command Centre shows where Nigeria is under pressure. Some northern states have over 90 pupils per teacher. Yet 18 states hold 56,000 teachers above the norm: idle capacity that a national shortage figure hides.” |
| 4 | 0:55–1:25 | **Scenario Planner.** Click **Hope-Edu: 13,000 classrooms**. Show the places KPI, then open **Klasora vs naive allocation**. | “Here is Objective 1, minimising waste. The government plans 13,000 new classrooms. Placed by Klasora's optimiser, where teachers can staff them, they fill about 455,000 new places. Building where the need looks biggest adds none: those states have no teachers for new rooms. Same money, very different result.” |
| 5 | 1:25–1:45 | Click **Repair before build**. Scroll to the Repair before build cards. | “Half of Nigeria's classrooms are in bad condition. With 100 billion naira reserved for repairs, Klasora repairs 33,000 classrooms where the most pupils sit, moving three and a half million children into safe rooms, before building anything new.” |
| 6 | 1:45–2:00 | **Retention and Gender.** Show the funnel and the risk map. | “Objective 2 is retention. Completion falls from 73 percent at primary to 54 at senior secondary. Klasora's retention priority sends junior secondary seats to the states where children are most likely to drop out. The gender gap is part of every ranking.” |
| 7 | 2:00–2:20 | **Sustainability Targeting.** Show the two levers, then hover a top state on the map. | “Objective 3 is SDG 12. Half a billion naira equips about 2,000 classes with a reusable sustainability curriculum and trains a teacher for each. Reusable textbooks avoid reprinting two million books. Targeting reaches 64 percent more priority learners than spreading the budget evenly.” |
| 8 | 2:20–2:35 | **Ask Klasora.** Click **Repair before build?** Open **How I got this**. | “Planners can also just ask. Ask Klasora is a Claude agent that answers by running the same tools, shows every step, and flags any number that no tool produced. It cannot make figures up.” |
| 9 | 2:35–2:45 | Sidebar: switch **Country → Tanzania**. Show its Command Centre map. | “And it is not just Nigeria. With Tanzania's own government statistics, the same tool plans 26 regions at Tanzania's standards, in shillings.” |
| 10 | 2:45–2:50 | **Home**, scroll to the footer, or show the closing deck slide. | “Klasora, by Team Future Imagined. See where your next teacher, classroom or textbook should go.” |

---

**If time runs short,** cut scene 6 (retention) to one sentence, or drop scene 9; keep scenes 4, 5 and 8,
which carry the main idea.

**Accuracy notes for the narrator** (so nothing is overstated):
- Say “about”, “nearly” or round figures as written; they match the app.
- Costs are assumptions; if asked, say so. Results are scenarios, not predictions.
- Repairs make existing pupils safer; they do not add new places.
- Retention seats are *steered* to high-risk states; we do not claim extra completions.
