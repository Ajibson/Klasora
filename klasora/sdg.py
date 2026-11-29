"""How Klasora maps to the UN Sustainable Development Goal targets. Target wording is the official UN text
(Resolution A/RES/71/313, global indicator framework). One source for the app, README and deck."""

from __future__ import annotations

TARGETS = {
    "12.5": ("By 2030, substantially reduce waste generation through prevention, reduction, recycling and reuse.",
             "Waste prevention and reuse"),
    "12.8": ("By 2030, ensure that people everywhere have the relevant information and awareness for sustainable "
             "development and lifestyles in harmony with nature. Indicator 12.8.1 tracks how far education for "
             "sustainable development is mainstreamed in national education policies, curricula, teacher education "
             "and student assessment.", "Education for sustainable development"),
    "12.2": ("By 2030, achieve the sustainable management and efficient use of natural resources.",
             "Efficient use of resources"),
    "4.1": ("By 2030, ensure that all girls and boys complete free, equitable and quality primary and secondary "
            "education leading to relevant and effective learning outcomes.", "Completion and learning"),
    "4.5": ("By 2030, eliminate gender disparities in education and ensure equal access to all levels of education "
            "for the vulnerable.", "Gender parity and equity"),
}

# target -> (what Klasora does, where in the app, the headline measure it reports)
ALIGNMENT = [
    ("12.5", "Uses idle classroom seats and surplus teachers before buying new; repairs classrooms in bad condition "
             "before replacing them; targets reusable textbooks so later cohorts reuse instead of reprinting.",
     "Scenario Planner · Sustainability Targeting · Impact",
     "Idle seats used, teachers redeployed, classrooms repaired, textbooks not reprinted, waste avoided (₦)"),
    ("12.8", "Pinpoints the states where sustainability curricula and reusable learning kits reach the most at-risk "
             "learners, and costs the rollout.",
     "Sustainability Targeting", "Targeting score 0–100; learners reached; targeted vs spread evenly"),
    ("12.2", "Reuse cuts paper use; repair keeps buildings already paid for in service.",
     "Sustainability Targeting · Scenario Planner", "Tonnes of paper avoided; replacement cost avoided"),
    ("4.1", "Plans places for out-of-school children, JSS seats where children drop out after primary, and can "
            "prioritise states where the fewest children learn to read.",
     "Scenario Planner · Retention and Gender · Learning Quality",
     "Places created; retention risk; foundational reading and numeracy"),
    ("4.5", "Puts the gender gap into every ranking and shows learning by sex, location and wealth.",
     "Command Centre · Retention and Gender · Learning Quality", "Girls per boy; reading gaps by group"),
]
