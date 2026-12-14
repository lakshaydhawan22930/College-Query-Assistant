// Syllabus chapters for each subject professors teach, used for the Topic dropdown in the booking form.

const CHAPTERS = {
  statistics: ["Descriptive statistics", "Probability & distributions", "Hypothesis testing", "Correlation & regression"],
  predictionmodels: ["Linear & logistic regression", "Decision trees & random forests", "Model evaluation & cross-validation", "Time-series forecasting"],
  java: ["OOP: classes, inheritance & polymorphism", "Exception handling", "Collections framework", "Multithreading"],
  "c++": ["Pointers & memory management", "Classes & OOP", "Templates & STL", "File handling & streams"],
  linux: ["Shell & basic commands", "File system & permissions", "Processes & job control", "Shell scripting (bash)"],
  html: ["Page structure & semantic tags", "Forms & inputs", "Tables, lists & media", "Accessibility basics"],
  javascript: ["Variables, types & functions", "DOM & events", "Async: promises & async/await", "ES6+ features"],
  reactjs: ["Components & JSX", "Props & state", "Hooks: useState & useEffect", "Routing & forms"],
  visionsystems: ["Image processing basics", "Feature detection", "CNNs for image classification", "Object detection"],
  nlp: ["Text preprocessing & tokenization", "Word embeddings", "Text classification & sentiment", "Transformers & language models"],
  sql: ["SELECT queries & filtering", "Joins", "GROUP BY & aggregate functions", "Subqueries & views"],
  cloudstorage: ["Object, block & file storage", "Buckets, access & permissions", "Backup, versioning & lifecycle", "Storage security & costs"],
  excel: ["Formulas & functions", "VLOOKUP & XLOOKUP", "Pivot tables & charts", "Data cleaning & conditional formatting"],
  postgresql: ["Tables, data types & constraints", "Indexes & query performance", "Transactions & locking", "Roles & permissions"],
};

// "React.js", "react js" and "ReactJS" all become "reactjs", so small spelling differences still match
function toKey(subject) {
  return subject.toLowerCase().replace(/[^a-z0-9+#]/g, "");
}

// The chapters for a subject, or [] if we don't have its syllabus yet
export function chaptersFor(subject) {
  return CHAPTERS[toKey(subject)] ?? [];
}

// "Java , C++" -> ["Java", "C++"]
export function subjectsOf(professor) {
  return professor.specialization.split(",").map((s) => s.trim()).filter(Boolean);
}
