"""Quiz generation service using Google Gemini API with rule-based NLP fallback."""

import json
import random
import re
from typing import Dict, List, Tuple

import requests
from sklearn.feature_extraction.text import TfidfVectorizer

from app.services.pdf_parser import chunk_text

STOPWORDS = {
    "about", "above", "after", "again", "against", "almost", "along", "already", "also",
    "although", "always", "among", "another", "around", "because", "become", "before",
    "being", "below", "between", "beyond", "cannot", "could", "during", "each", "either",
    "enough", "every", "first", "following", "found", "further", "given", "great",
    "having", "hence", "however", "important", "including", "instead", "into", "large",
    "later", "many", "might", "more", "most", "much", "must", "neither", "never", "often",
    "other", "others", "otherwise", "overall", "particular", "perhaps", "rather", "several",
    "should", "since", "small", "some", "sometimes", "still", "such", "than", "that",
    "their", "them", "then", "there", "therefore", "these", "they", "this", "those",
    "though", "through", "thus", "together", "toward", "under", "until", "using", "usually",
    "various", "very", "well", "were", "what", "when", "where", "whereas", "which", "while",
    "with", "within", "without", "would",
}

TOPIC_KEYWORDS: Dict[str, List[str]] = {
    "Python": ["python", "function", "lambda", "list", "dictionary", "comprehension", "decorator", "generator"],
    "SQL": ["sql", "select", "join", "group by", "having", "where", "window", "query", "database", "primary key"],
    "Pandas": ["pandas", "dataframe", "series", "groupby", "merge", "fillna", "dropna", "isna", "csv"],
    "NumPy": ["numpy", "ndarray", "array", "vectorized", "broadcasting", "matrix", "dot product"],
    "Statistics": ["mean", "median", "variance", "standard deviation", "hypothesis", "p-value", "correlation", "anova", "regression"],
    "Probability": ["probability", "bayes", "distribution", "normal", "binomial", "poisson", "random variable", "expected value"],
    "Machine Learning": ["supervised", "unsupervised", "overfitting", "cross-validation", "classification", "clustering", "gradient descent", "random forest"],
    "Scikit-learn": ["scikit-learn", "sklearn", "pipeline", "fit", "transform", "train_test_split", "gridsearchcv"],
    "Data Visualization": ["matplotlib", "seaborn", "chart", "histogram", "scatter", "heatmap", "boxplot", "visualization"],
    "Power BI": ["power bi", "dax", "power query", "dashboard", "slicer"],
    "Tableau": ["tableau", "calculated field", "workbook", "story", "lod"],
    "Excel": ["excel", "vlookup", "xlookup", "pivot table", "spreadsheet"],
    "Deep Learning": ["neural network", "backpropagation", "activation", "epoch", "cnn", "rnn", "dropout"],
    "NLP": ["nlp", "tokenization", "tf-idf", "cosine similarity", "embedding", "transformer", "lemmatization", "sentiment"],
    "Feature Engineering": ["feature engineering", "one-hot", "scaling", "normalization", "imputation", "encoding"],
    "A/B Testing": ["a/b testing", "control group", "treatment", "conversion", "significance", "lift"],
    "ETL & Data Pipelines": ["etl", "extract", "transform", "load", "pipeline", "warehouse", "staging"],
    "Apache Spark": ["spark", "pyspark", "rdd", "partition", "distributed"],
    "HTML5 & CSS3": ["html", "css", "flexbox", "grid", "semantic", "responsive", "dom", "selector", "viewport"],
    "JavaScript": ["javascript", "es6", "promise", "async", "await", "closure", "event loop", "fetch", "callback"],
    "TypeScript": ["typescript", "interface", "type annotation", "generic", "enum", "tsc"],
    "React": ["react", "jsx", "component", "usestate", "useeffect", "props", "virtual dom", "hooks"],
    "Node.js & Express": ["node.js", "nodejs", "express", "middleware", "router", "npm", "event-driven"],
    "REST APIs": ["rest", "http", "endpoint", "status code", "json", "cors", "jwt", "authentication"],
    "Docker & DevOps": ["docker", "container", "dockerfile", "kubernetes", "ci/cd", "pipeline", "deployment"],
    "AWS & Cloud": ["aws", "s3", "ec2", "lambda", "cloud", "iam", "load balancer"],
    "UI/UX Design": ["figma", "wireframe", "prototype", "accessibility", "usability", "design system"],
    "Cybersecurity": ["owasp", "xss", "sql injection", "csrf", "encryption", "tls", "authentication"],
    "Generative AI & LLMs": ["llm", "prompt engineering", "rag", "langchain", "vector database", "hallucination", "fine-tuning"],
    "Java & Spring Boot": ["java", "spring boot", "jvm", "dependency injection", "maven", "hibernate"],
    "QA & Automation": ["selenium", "playwright", "unit test", "e2e", "assertion", "regression test", "test suite"],
    "Kubernetes & Linux": ["kubernetes", "pod", "deployment", "linux", "bash", "systemd", "kubectl"],
    "Blockchain & Web3": ["blockchain", "solidity", "smart contract", "ethereum", "gas", "wallet", "web3"],
    "Embedded & IoT": ["microcontroller", "mqtt", "gpio", "uart", "rtos", "firmware", "sensor"],
    "Computer Vision": ["opencv", "image segmentation", "bounding box", "yolo", "edge detection", "cnn"],
}

DOMAIN_DISTRACTORS = [
    "Standard Deviation", "Cross-Validation", "Cosine Similarity", "Gradient Descent",
    "TF-IDF Vectorization", "DataFrame Merge", "Window Function", "Hypothesis Testing",
    "Feature Scaling", "Confusion Matrix", "Logistic Regression", "Random Forest",
    "Virtual DOM", "Event Loop", "Middleware", "Flexbox Layout", "JWT Authentication",
    "Docker Container", "State Hook", "REST Endpoint",
]

SKILL_PRACTICE_NOTES: Dict[str, str] = {
    "Python": (
        "Python supports list comprehensions for concise sequence transformations and generators with yield for lazy iteration. "
        "Dictionaries store key-value pairs in O(1) average lookup time using hash tables. "
        "Virtual environments isolate project dependencies while pip installs packages from PyPI. "
        "Lambda expressions create small anonymous functions often passed to sorted(), map(), or filter(). "
        "Exception handling uses try, except, else, and finally blocks to manage runtime errors cleanly."
    ),
    "SQL": (
        "SQL SELECT statements filter individual rows using WHERE before grouping records with GROUP BY. "
        "The HAVING clause filters aggregated groups after GROUP BY has been computed. "
        "INNER JOIN returns only matching rows from both tables, whereas LEFT JOIN retains all rows from the left table. "
        "Window functions such as ROW_NUMBER(), RANK(), and SUM() OVER calculate values across partitions without collapsing rows. "
        "Indexes speed up read queries on frequently filtered columns at the cost of extra write overhead."
    ),
    "Pandas": (
        "Pandas provides the one-dimensional Series and two-dimensional DataFrame built on NumPy arrays. "
        "Missing values represented as NaN can be detected with isna() and handled using fillna() or dropna(). "
        "DataFrame.groupby() implements the split-apply-combine pattern for grouped summary statistics. "
        "The pd.merge() function combines DataFrames on key columns using inner, left, right, or outer joins. "
        "Vectorized column operations avoid slow Python row loops like iterrows()."
    ),
    "Machine Learning": (
        "Supervised learning trains models on labeled examples for regression or classification, while unsupervised learning discovers patterns like clusters. "
        "Overfitting occurs when a model memorizes training noise and performs poorly on unseen test data. "
        "K-fold cross-validation partitions data into k folds to measure out-of-sample generalization reliably. "
        "Regularization techniques such as L1 Lasso and L2 Ridge penalize large weights to reduce variance. "
        "Precision measures TP/(TP+FP) while Recall measures TP/(TP+FN) in binary classification."
    ),
    "Power BI": (
        "Power BI uses Power Query for ETL data cleaning and shaping before loading tables into the data model. "
        "DAX (Data Analysis Expressions) is the formula language used to create calculated columns and dynamic measures. "
        "Star schema modeling separates fact tables containing transactions from dimension tables containing descriptive attributes. "
        "Slicers and cross-filtering allow dashboard viewers to segment KPI visuals interactively. "
        "Row-Level Security restricts data visibility based on user roles in the Power BI service."
    ),
    "Tableau": (
        "Tableau distinguishes between blue discrete pills that create headers and green continuous pills that draw axes. "
        "Level of Detail (LOD) expressions such as FIXED, INCLUDE, and EXCLUDE control aggregation granularity independently of the view. "
        "Calculated fields derive new metrics, ratios, and conditional flags directly inside workbooks. "
        "Parameters let users dynamically adjust thresholds, top-N filters, and what-if simulations. "
        "Tableau extracts (.hyper) compress snapshots for fast in-memory visual querying."
    ),
    "A/B Testing": (
        "A/B testing randomly assigns users into control and treatment cohorts to measure causal product impact. "
        "Statistical power depends on sample size, baseline conversion rate, and minimum detectable effect. "
        "A p-value below the chosen alpha threshold (commonly 0.05) rejects the null hypothesis of no difference. "
        "Randomization checks verify Sample Ratio Mismatch (SRM) is absent before trusting experiment metrics. "
        "Peeking early at p-values inflates false positive rates unless sequential testing corrections are applied."
    ),
    "Feature Engineering": (
        "Feature engineering transforms raw attributes into informative predictors that improve model accuracy. "
        "Standardization scales numeric features to zero mean and unit variance, which helps distance-based and linear models. "
        "One-hot encoding converts nominal categories into binary indicator columns without imposing false ordering. "
        "Target leakage happens when future or label-derived information accidentally enters training features. "
        "Polynomial and interaction features capture non-linear relationships for linear models."
    ),
    "NLP": (
        "TF-IDF weights terms higher when they appear frequently in a document but rarely across the wider corpus. "
        "Cosine similarity measures the angle between two TF-IDF or embedding vectors regardless of document length. "
        "Tokenization splits raw text into words or subwords, while lemmatization reduces words to their dictionary base form. "
        "Stopword removal filters ultra-common words like 'the' and 'is' when bag-of-words features are used. "
        "Transformer models use self-attention to capture long-range contextual dependencies across tokens."
    ),
    "ETL & Data Pipelines": (
        "ETL stands for Extract, Transform, and Load—pulling raw data from sources, cleaning it, and writing to an analytics warehouse. "
        "Idempotent pipelines produce the same destination state even if a job is safely retried after failure. "
        "Incremental loading processes only newly created or updated records using watermark timestamps. "
        "Schema validation checks column types and null constraints early to prevent silent downstream corruption. "
        "Partitioning tables by date accelerates analytical queries and reduces scan costs."
    ),
    "Apache Spark": (
        "Apache Spark processes large datasets in parallel across distributed cluster executors in memory. "
        "Transformations such as filter() and map() are lazily evaluated until an action like count() or collect() is called. "
        "Spark DataFrames use the Catalyst optimizer to plan efficient physical execution graphs. "
        "Wide transformations like groupBy() or join() trigger a network shuffle across partitions. "
        "Caching frequently reused DataFrames avoids recomputing expensive lineage stages."
    ),
    "HTML5": (
        "Semantic HTML5 elements like header, nav, main, article, and footer improve accessibility and SEO structure. "
        "The alt attribute on img tags provides screen-reader descriptions and fallback text when images fail to load. "
        "Form inputs support native validation attributes such as required, minlength, pattern, and type='email'. "
        "The viewport meta tag enables responsive scaling across mobile and desktop screens. "
        "ARIA attributes enhance assistive technology navigation for custom interactive widgets."
    ),
    "CSS3": (
        "CSS Flexbox arranges elements along a single main or cross axis using justify-content and align-items. "
        "CSS Grid creates two-dimensional row and column layouts with grid-template-columns and gap. "
        "Media queries apply responsive styles conditionally based on viewport width or color-scheme preferences. "
        "CSS custom properties (variables) defined under :root enable dynamic light and dark theme switching. "
        "The CSS box model consists of content, padding, border, and margin layers."
    ),
    "JavaScript": (
        "JavaScript uses an event loop and callback queue to handle asynchronous I/O without blocking the main thread. "
        "Promises and async/await syntax simplify chaining asynchronous Fetch API network requests cleanly. "
        "Closures allow inner functions to retain access to outer lexical scope variables after the outer function returns. "
        "Array methods like map(), filter(), and reduce() transform data declaratively without mutating the original array. "
        "Strict equality (===) checks both value and type without implicit type coercion."
    ),
    "TypeScript": (
        "TypeScript adds static type checking on top of JavaScript to catch interface mismatches at compile time. "
        "Interfaces and type aliases define clear contracts for API payloads, props, and function signatures. "
        "Generics allow reusable functions and components to preserve type safety across multiple data types. "
        "Union types combine multiple allowed types while narrowing checks safely handle each branch. "
        "The TypeScript compiler (tsc) transpiles typed source files into standard browser-compatible JavaScript."
    ),
    "React": (
        "React builds user interfaces from composable, reusable components that accept read-only props. "
        "The useState hook manages local reactive state and triggers re-renders when updated via its setter function. "
        "The useEffect hook synchronizes components with external systems such as data fetching or subscriptions. "
        "React's Virtual DOM diffs component trees efficiently before batching minimal updates to the real DOM. "
        "Unique key props help React identify list items reliably across insertions, reordering, and deletions."
    ),
    "Node.js": (
        "Node.js executes JavaScript on the server using Chrome's V8 engine and a non-blocking event-driven I/O model. "
        "npm manages third-party server packages and scripts defined in package.json. "
        "Streams process large files or HTTP payloads chunk by chunk without loading everything into memory at once. "
        "Environment variables via process.env keep API secrets and database credentials out of source code. "
        "Middleware functions intercept incoming requests for logging, authentication, and JSON body parsing."
    ),
    "Express.js": (
        "Express.js is a minimalist Node.js web framework built around routing and composable middleware chains. "
        "Middleware functions receive req, res, and next() to inspect requests or short-circuit responses. "
        "Express Router modularizes API endpoints by resource such as users, auth, and internships. "
        "Error-handling middleware accepts four arguments (err, req, res, next) to return consistent JSON error responses. "
        "CORS middleware configures Cross-Origin Resource Sharing headers for frontend clients."
    ),
    "REST APIs": (
        "REST APIs use standard HTTP methods: GET for reading, POST for creating, PUT/PATCH for updating, and DELETE for removing resources. "
        "HTTP status codes communicate outcomes: 200 OK, 201 Created, 400 Bad Request, 401 Unauthorized, and 404 Not Found. "
        "Stateless requests carry authentication tokens such as JWT Bearer headers on each call. "
        "Idempotent methods like PUT and DELETE produce the same server state if safely retried. "
        "Pagination with limit and offset prevents oversized JSON payloads on large collections."
    ),
    "Docker": (
        "Docker packages applications and their runtime dependencies into portable, isolated containers. "
        "A Dockerfile defines step-by-step build instructions including FROM, COPY, RUN, and CMD layers. "
        "Containers share the host OS kernel while isolating filesystems, processes, and network ports. "
        "Docker Compose orchestrates multi-container stacks such as a web app connected to a MySQL database. "
        "Layer caching speeds up image rebuilds when stable dependency steps precede frequently edited code."
    ),
    "AWS": (
        "AWS EC2 provides virtual compute servers while AWS Lambda runs serverless functions on demand. "
        "Amazon S3 offers durable object storage for static assets, backups, and data lakes. "
        "IAM (Identity and Access Management) enforces least-privilege permissions using roles and policies. "
        "Amazon RDS manages relational databases like MySQL and PostgreSQL with automated backups. "
        "Load balancers distribute incoming web traffic across multiple availability zones for high availability."
    ),
    "Cybersecurity": (
        "SQL injection occurs when untrusted user input alters database queries and is prevented by parameterized queries. "
        "Cross-Site Scripting (XSS) injects malicious scripts into web pages and is mitigated by output escaping and CSP headers. "
        "CSRF tokens ensure state-changing POST requests originate from the authenticated site itself. "
        "Passwords must be stored using slow salted cryptographic hashes rather than plain text. "
        "HTTPS/TLS encrypts data in transit to protect credentials and session cookies from interception."
    ),
    "Figma": (
        "Figma uses reusable Components and Variants to maintain consistent buttons, cards, and design systems. "
        "Auto Layout dynamically resizes frames and spacing as text or child elements change. "
        "Interactive prototyping links screens with transitions to test user flows before writing code. "
        "Color and typography styles keep visual tokens synchronized across an entire product team. "
        "Accessibility contrast checks ensure text remains legible against light and dark backgrounds."
    ),
    "LLMs & Prompt Engineering": (
        "Retrieval-Augmented Generation (RAG) grounds large language model responses in external vector database documents to reduce hallucinations. "
        "Few-shot prompting supplies input-output examples inside the prompt to steer formatting and reasoning quality. "
        "System prompts establish consistent persona, constraints, and structured JSON output schemas. "
        "Temperature controls sampling randomness while lower values make deterministic technical answers more reliable. "
        "Chunking documents with overlap preserves context across retrieved passages."
    ),
    "Java": (
        "Java compiles source code into platform-independent bytecode executed by the Java Virtual Machine (JVM). "
        "Strong static typing catches class and interface mismatches during compilation before runtime. "
        "Java Collections Framework provides List, Set, and HashMap with predictable performance guarantees. "
        "Interfaces and abstract classes support clean dependency inversion and polymorphism. "
        "Garbage collection automatically reclaims unreferenced heap objects."
    ),
    "Spring Boot": (
        "Spring Boot uses auto-configuration and starter dependencies to launch production Java web services rapidly. "
        "Dependency injection wires @Service and @Repository beans cleanly via constructor injection. "
        "@RestController maps HTTP GET, POST, PUT, and DELETE endpoints with automatic JSON serialization. "
        "Spring Data JPA generates repository queries from method names over relational databases. "
        "Spring Actuator exposes health checks and metrics endpoints for production observability."
    ),
    "Selenium": (
        "Selenium automates real web browsers across Chrome, Firefox, and Edge for end-to-end regression testing. "
        "Explicit waits poll for dynamic elements to become visible or clickable rather than using brittle fixed sleeps. "
        "The Page Object Model separates UI locators from test assertions for maintainable test suites. "
        "CSS selectors and stable data-testid attributes prevent locator breakage during styling updates. "
        "Headless execution lets CI/CD runners execute browser tests rapidly without a display server."
    ),
    "Kubernetes": (
        "Kubernetes orchestrates containerized workloads across clusters with self-healing Pod scheduling. "
        "A Deployment manages desired replica counts and zero-downtime rolling updates. "
        "Services expose Pods internally or externally using stable DNS names and load balancing. "
        "ConfigMaps and Secrets decouple environment configuration from container images. "
        "Liveness and readiness probes tell Kubernetes when containers are healthy and ready for traffic."
    ),
    "Linux": (
        "Linux file permissions use read, write, and execute bits for owner, group, and others via chmod. "
        "Pipes and redirection chain lightweight CLI utilities like grep, awk, and sort cleanly. "
        "systemd manages background daemon services, automatic restarts, and journalctl logs. "
        "SSH keys provide passwordless cryptographic authentication for remote server administration. "
        "Commands like ss, top, and df diagnose open ports, CPU load, and disk usage."
    ),
    "Solidity": (
        "Solidity is a statically typed language for writing smart contracts compiled to EVM bytecode. "
        "State-changing transactions consume gas proportional to storage writes and computation steps. "
        "Modifiers like onlyOwner enforce access control checks before executing privileged functions. "
        "The Checks-Effects-Interactions pattern prevents reentrancy vulnerabilities during Ether transfers. "
        "Events emit indexed logs so decentralized frontends can react to on-chain state changes."
    ),
    "OpenCV": (
        "OpenCV represents images as NumPy arrays in BGR channel order by default. "
        "Gaussian blurring reduces high-frequency noise prior to Canny edge detection or thresholding. "
        "Perspective transforms and contour detection extract document boundaries and object shapes. "
        "Color-space conversion between BGR, RGB, and HSV simplifies robust object tracking under lighting shifts. "
        "DNN module inference integrates pretrained ONNX and PyTorch vision models into real-time pipelines."
    ),
    "Product Strategy": (
        "Product discovery validates user pain points through interviews and funnel data before engineering investment. "
        "A North Star Metric captures the core recurring value delivered to users across the product. "
        "RICE scoring prioritizes roadmap ideas by Reach, Impact, Confidence, and Effort. "
        "PRDs align engineering, design, and analytics around clear acceptance criteria and success metrics. "
        "Post-launch cohort analysis measures retention lift rather than vanity sign-up counts."
    ),
}


def build_skill_practice_text(skill_name: str) -> str:
    """Return focused study material for a requested skill practice quiz."""
    if skill_name in SKILL_PRACTICE_NOTES:
        return SKILL_PRACTICE_NOTES[skill_name]
    return (
        f"{skill_name} is an essential competency in modern Data Science and Data Analytics workflows. "
        f"Practitioners apply {skill_name} to clean messy datasets, validate assumptions, and extract actionable insights. "
        f"Combining {skill_name} with SQL querying, Python scripting, and clear visualization strengthens analytical rigor. "
        f"Understanding edge cases, evaluation metrics, and reproducible workflows is critical when using {skill_name} in production. "
        f"Teams evaluate {skill_name} proficiency through hands-on data projects, error analysis, and structured problem solving."
    )


def infer_topic_tag(sentence: str, fallback_topic: str = "Data Science") -> str:
    """Infer the closest Data Science / Analytics topic tag for a sentence."""
    lower = sentence.lower()
    best_topic = fallback_topic or "Data Science"
    best_hits = 0
    for topic, keywords in TOPIC_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in lower)
        if hits > best_hits:
            best_hits = hits
            best_topic = topic
    return best_topic


def _call_gemini_api(text: str, num_questions: int, focus_topic: str, api_key: str, model: str) -> List[dict]:
    """Call Google Gemini REST API to generate structured MCQs with hints."""
    chunks = chunk_text(text, chunk_size=2500, overlap=150)
    condensed = "\n\n---\n\n".join(chunks[:4])[:9000]
    topic_hint = f" Focus especially on the topic: {focus_topic}." if focus_topic else ""

    prompt = (
        f"You are an expert Data Science & Analytics educator. Generate exactly {num_questions} "
        f"high-quality multiple-choice questions strictly grounded in the study material below.{topic_hint}\n\n"
        "Return a JSON array of objects with exact keys:\n"
        "- question_text (string)\n"
        "- option_a, option_b, option_c, option_d (strings)\n"
        "- correct_option ('A', 'B', 'C', or 'D')\n"
        "- explanation (1-2 concise sentences)\n"
        "- hint (short clue without giving away the exact option)\n"
        "- difficulty ('Easy', 'Medium', or 'Hard')\n"
        "- topic_tag (short label like 'Python', 'SQL', 'Pandas', 'Statistics', 'Machine Learning', 'NLP')\n\n"
        f"STUDY MATERIAL:\n{condensed}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"},
    }
    resp = requests.post(url, json=payload, timeout=35)
    resp.raise_for_status()
    data = resp.json()

    raw_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    raw_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.IGNORECASE | re.DOTALL).strip()
    parsed = json.loads(raw_text)
    if isinstance(parsed, dict) and "questions" in parsed:
        parsed = parsed["questions"]

    valid_questions: List[dict] = []
    for item in parsed:
        if not isinstance(item, dict):
            continue
        q_text = str(item.get("question_text", "")).strip()
        opts = [str(item.get(f"option_{k}", "")).strip() for k in ("a", "b", "c", "d")]
        correct = str(item.get("correct_option", "")).strip().upper()
        if not q_text or any(not o for o in opts) or correct not in {"A", "B", "C", "D"}:
            continue
        diff = str(item.get("difficulty", "Medium")).strip().title()
        if diff not in {"Easy", "Medium", "Hard"}:
            diff = "Medium"
        topic = str(item.get("topic_tag", focus_topic or "Data Science")).strip()[:90]
        valid_questions.append(
            {
                "question_text": q_text,
                "option_a": opts[0][:480],
                "option_b": opts[1][:480],
                "option_c": opts[2][:480],
                "option_d": opts[3][:480],
                "correct_option": correct,
                "explanation": str(item.get("explanation", "Derived from the uploaded study material.")).strip(),
                "hint": str(item.get("hint", f"Think about core concepts in {topic}.")).strip(),
                "difficulty": diff,
                "topic_tag": topic,
            }
        )

    return valid_questions[:num_questions]


def _extract_candidate_terms(text: str) -> List[str]:
    """Extract significant domain/document terms using TF-IDF and regex."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 25]
    terms: List[str] = []

    if len(sentences) >= 2:
        try:
            vec = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                token_pattern=r"(?u)\b[A-Za-z][A-Za-z0-9_-]{3,}\b",
                max_features=60,
            )
            matrix = vec.fit_transform(sentences)
            scores = matrix.sum(axis=0).A1
            vocab = vec.get_feature_names_out()
            ranked = sorted(zip(vocab, scores), key=lambda x: x[1], reverse=True)
            for term, _ in ranked:
                words_in_term = term.lower().split()
                if len(term) >= 4 and all(w not in STOPWORDS for w in words_in_term):
                    if not (len(words_in_term) == 2 and words_in_term[0] in {"fold", "based", "wide"}):
                        terms.append(term)
        except Exception:
            pass

    special_tokens = re.findall(r"\b(?:[A-Z][a-zA-Z0-9_+-]{2,}|[a-z]+_[a-z_]+(?:\(\))?)\b", text)
    for tok in special_tokens:
        if tok.lower() not in STOPWORDS and tok not in terms:
            terms.append(tok)

    return terms


def _pick_key_term(sentence: str, candidate_terms: List[str]) -> str:
    """Select the best informative term inside a sentence to blank out."""
    for term in candidate_terms:
        pattern = r"\b" + re.escape(term) + r"\b"
        match = re.search(pattern, sentence, flags=re.IGNORECASE)
        if match and len(match.group(0)) >= 4:
            return match.group(0)

    words = re.findall(r"\b[A-Za-z][A-Za-z0-9_+-]{4,}\b", sentence)
    filtered = [w for w in words if w.lower() not in STOPWORDS]
    return max(filtered, key=len) if filtered else ""


def _generate_rule_based_quiz(text: str, num_questions: int, focus_topic: str = "") -> List[dict]:
    """Generate 5-15 deterministic NLP-based MCQs from document chunks."""
    chunks = chunk_text(text, chunk_size=900, overlap=100)
    full_text = " ".join(chunks)
    candidate_terms = _extract_candidate_terms(full_text)
    raw_sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+|\n+", full_text)
        if 35 <= len(s.strip()) <= 260
    ]

    seen_s = set()
    sentences = []
    for s in raw_sentences:
        norm = s.lower()
        if norm not in seen_s:
            seen_s.add(norm)
            sentences.append(s)

    distractor_pool = list(
        dict.fromkeys([t.title() if t.islower() and len(t) > 4 else t for t in candidate_terms] + DOMAIN_DISTRACTORS)
    )
    questions: List[dict] = []
    used_answers = set()

    for idx, sent in enumerate(sentences):
        if len(questions) >= num_questions:
            break
        key_term = _pick_key_term(sent, candidate_terms)
        if not key_term or key_term.lower() in used_answers:
            continue

        blanked = re.sub(r"\b" + re.escape(key_term) + r"\b", "______", sent, count=1, flags=re.IGNORECASE)
        if "______" not in blanked:
            continue

        used_answers.add(key_term.lower())
        answer_display = key_term if any(c.isupper() for c in key_term) or "_" in key_term else key_term.title()

        distractors = [
            d for d in distractor_pool
            if d.lower() != answer_display.lower() and d.lower() not in sent.lower()
        ]
        if len(distractors) < 3:
            distractors = [d for d in DOMAIN_DISTRACTORS if d.lower() != answer_display.lower()]
        rng = random.Random(hash(sent) & 0xFFFFFFFF)
        chosen_distractors = rng.sample(distractors, min(3, len(distractors)))

        options = [answer_display] + chosen_distractors
        while len(options) < 4:
            options.append(f"Concept {len(options) + 1}")
        rng.shuffle(options)

        correct_idx = options.index(answer_display)
        correct_letter = ["A", "B", "C", "D"][correct_idx]
        topic = infer_topic_tag(sent, fallback_topic=focus_topic or "Data Science")
        difficulty = "Easy" if idx % 3 == 0 else ("Medium" if idx % 3 == 1 else "Hard")

        questions.append(
            {
                "question_text": f"Complete the concept from your study notes:\n\"{blanked}\"",
                "option_a": options[0][:480],
                "option_b": options[1][:480],
                "option_c": options[2][:480],
                "option_d": options[3][:480],
                "correct_option": correct_letter,
                "explanation": f"According to the source notes: \"{sent}\"",
                "hint": f"Focus on the {topic} term starting with '{answer_display[0].upper()}' ({len(answer_display)} chars).",
                "difficulty": difficulty,
                "topic_tag": topic,
            }
        )

    backup_bank = [
        (
            f"In {focus_topic or 'Data Science'}, why is validating data quality before modeling essential?",
            "It eliminates the need for evaluation metrics",
            "Missing values and schema errors distort statistical estimates and model predictions",
            "It automatically doubles dataset sample size",
            "It converts unsupervised tasks into supervised tasks",
            "B",
            "Clean, validated inputs prevent garbage-in-garbage-out failures in analytics and ML pipelines.",
            "Think about how dirty or missing inputs affect statistical models.",
            "Easy",
            focus_topic or "Data Science",
        ),
        (
            "Which evaluation practice best estimates how a predictive model generalizes to unseen data?",
            "Testing on the exact training rows only",
            "K-fold cross-validation or a held-out test split",
            "Dropping all categorical columns",
            "Increasing learning rate until loss oscillates",
            "B",
            "Cross-validation and held-out splits prevent overly optimistic accuracy estimates caused by overfitting.",
            "Look for the method that tests the model on data it hasn't seen during training.",
            "Medium",
            "Machine Learning",
        ),
        (
            "When querying relational tables in SQL, which clause filters grouped aggregate results?",
            "WHERE",
            "ORDER BY",
            "HAVING",
            "DISTINCT",
            "C",
            "HAVING evaluates conditions on aggregated groups after GROUP BY, whereas WHERE filters raw rows beforehand.",
            "This clause always comes right after GROUP BY.",
            "Medium",
            "SQL",
        ),
        (
            "What does TF-IDF cosine similarity measure in text analytics?",
            "Total character length of two documents",
            "Lexical alignment between weighted term vectors regardless of document length",
            "Database foreign key integrity",
            "Time complexity of sorting algorithms",
            "B",
            "Cosine similarity compares the angle between TF-IDF vectors, making it ideal for skill and document matching.",
            "Cosine compares direction/angle between vectors rather than raw magnitude.",
            "Medium",
            "NLP",
        ),
        (
            "Which Pandas operation follows the split-apply-combine paradigm?",
            "df.groupby()",
            "df.head()",
            "df.dtypes",
            "df.reset_index()",
            "A",
            "groupby() splits records by keys, applies an aggregation function, and combines the summarized outputs.",
            "You use this method when computing means or counts per category.",
            "Easy",
            "Pandas",
        ),
    ]

    for bq in backup_bank:
        if len(questions) >= num_questions:
            break
        questions.append(
            {
                "question_text": bq[0],
                "option_a": bq[1],
                "option_b": bq[2],
                "option_c": bq[3],
                "option_d": bq[4],
                "correct_option": bq[5],
                "explanation": bq[6],
                "hint": bq[7],
                "difficulty": bq[8],
                "topic_tag": bq[9],
            }
        )

    return questions[:num_questions]


def generate_quiz(
    text: str,
    num_questions: int = 8,
    focus_topic: str = "",
    api_key: str = "",
    model: str = "gemini-2.5-flash",
) -> Tuple[List[dict], str]:
    """Generate 5-15 MCQs using Gemini API when configured, otherwise rule-based NLP fallback."""
    clamped_count = max(5, min(15, int(num_questions)))

    if api_key:
        try:
            ai_questions = _call_gemini_api(text, clamped_count, focus_topic, api_key, model)
            if len(ai_questions) >= 5:
                return ai_questions, "gemini"
        except Exception:
            pass

    fallback_questions = _generate_rule_based_quiz(text, clamped_count, focus_topic)
    return fallback_questions, "rule_based"
