/* The question, the rule and the takeaway around each animation of this subject. Shown by assets/whypanels.js.
   key: [question, rule, takeaway], all HTML. Check with: node tools/why-build/check.js testng */
WHY.add({
  "flow:testng-advanced/listenerflow": ["A guest in the corner writes down all that happens at a party. When do they write?",
    "start, each test, pass or fail, finish",
    "A listener reacts to events, so the tests stay free of logging code."],
  "flow:testng-advanced/framework": ["A house has a base, walls and a roof. What does a test framework have?",
    "tests, pages, driver, data and settings",
    "Each layer uses only the one below, and changes stay small."],
  "tnglife": ["School, class, lesson: what do you do once a day and what before each lesson?",
    "suite, test, class, method: outside in, then back",
    "Put costly setup high up, and fresh data in BeforeMethod."],
  "flow:testng-foundations/depends": ["If the door does not open, can you check the kitchen?",
    "needed test failed: skip the rest, alwaysRun still runs",
    "A skipped test is not broken, so look at the first one that failed."],
  "flow:testng-suites-data/suitetree": ["A box holds bags and the bags hold toys. How do you say play only with these two?",
    "suite, test, classes, methods",
    "The XML file chooses what runs, and the code stays as it is."],
  "tnggroups": ["Children wear red or blue caps. Who comes when you call red, but not blue?",
    "in an included group and in no excluded one",
    "Exclude always wins."]
});
