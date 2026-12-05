"""Classement déterministe des dépôts selon leurs sujets et leur description."""
THEMES = {
    "🌍 Information générale": ["awesome", "learn", "education", "tutorial", "wiki", "resource"],
    "🕵️ OSINT & Sécurité": ["security", "osint", "pentest", "hacking", "vulnerability", "privacy", "cyber", "exploit"],
    "💻 Développement Web": ["web", "html", "css", "frontend", "react", "vue", "angular", "backend", "javascript", "typescript"],
    "🛠️ Outils de développement": ["developer-tool", "devtool", "editor", "ide", "debug", "git", "cli", "code-editor"],
    "🤖 IA & Machine Learning": ["ai", "artificial-intelligence", "machine-learning", "deep-learning", "llm", "neural", "pytorch", "tensorflow"],
    "☁️ DevOps & Infrastructure": ["devops", "docker", "kubernetes", "cloud", "terraform", "linux-server", "ci-cd", "deployment"],
    "🗄️ Bases de données & Data": ["database", "data", "sql", "analytics", "big-data", "postgresql", "sqlite"],
    "📱 Mobile & Desktop": ["mobile", "android", "ios", "desktop", "electron", "flutter", "react-native"],
    "🎮 Jeux & Multimédia": ["game", "gaming", "media", "video", "audio", "music", "graphics", "3d"],
    "⚙️ Langages & Systèmes": ["programming-language", "compiler", "systems", "rust", "golang", "python", "java", "operating-system"],
    "🔗 Blockchain & Crypto": ["blockchain", "crypto", "ethereum", "web3", "bitcoin", "solidity"],
    "🧩 Automatisation & Productivité": ["automation", "productivity", "workflow", "bot", "task", "notion", "productivity-tool"],
}
DEFAULT_THEME = "📦 Divers"


def classify(repo):
    """Retourne le thème au meilleur score : sujets 5, nom 3, description 1."""
    topics = [str(x).lower() for x in (repo.get("topics") or [])]
    name = str(repo.get("name") or repo.get("full_name") or "").lower()
    description = str(repo.get("description") or "").lower()
    scores = {theme: 0 for theme in THEMES}
    for theme, keywords in THEMES.items():
        for word in keywords:
            if any(word in topic for topic in topics):
                scores[theme] += 5
            if word in name:
                scores[theme] += 3
            if word in description:
                scores[theme] += 1
    winner = max(scores, key=scores.get)
    return winner if scores[winner] else DEFAULT_THEME
