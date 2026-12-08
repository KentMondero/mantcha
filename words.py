import random

WORD_BANKS = {
    "NETWORKING": {
        "ARP", "BANDWIDTH", "BGP", "BRIDGE", "CIDR", "DHCP", "DNS", "DOMAIN",
        "ETHERNET", "FIBER", "FIREWALL", "FRAME", "GATEWAY", "HOST", "HTTP",
        "HTTPS", "HUB", "ICMP", "IMAP", "INTERNET", "INTRANET", "IPV4", "IPV6",
        "LAN", "LATENCY", "LINK", "MAC", "MESH", "MODEM", "MTU", "NAT", "NIC",
        "NODE", "PACKET", "PEER", "PING", "PORT", "PROTOCOL", "PROXY", "QUIC",
        "ROUTER", "SERVER", "SMTP", "SNMP", "SOCKET", "SSH", "SSL", "SUBNET",
        "SWITCH", "TCP", "TLS", "TOPOLOGY", "TTL", "UDP", "URI", "URL",
        "VLAN", "VPN", "WAN", "WIFI", "WLAN",
    },
    "UI_UX": {
        "ALIGN", "ARIA", "ASSET", "AVATAR", "BADGE", "BUTTON", "CARD",
        "CLICK", "COLOR", "CONTRAST", "CURSOR", "DARK", "DIALOG", "DRAFT",
        "DRAWER", "DROPDOWN", "EASING", "FIGMA", "FLOW", "FOCUS", "FONT",
        "FOOTER", "FORM", "FRAME", "GESTURE", "GRID", "HEADER", "HERO",
        "HOVER", "ICON", "INPUT", "JOURNEY", "LABEL", "LAYER", "LAYOUT",
        "LIGHT", "MARGIN", "MENU", "MODAL", "MOCKUP", "NAVBAR", "PADDING",
        "PANEL", "PERSONA", "PIXEL", "POPUP", "PROTOTYPE", "SCALE", "SCROLL",
        "SLIDER", "SPACE", "STATE", "STYLE", "SWIPE", "TAB", "THEME", "TOAST",
        "TOOLTIP", "TOUCH", "USABILITY", "USER", "VIEWPORT", "WIREFRAME",
    },
    "GRAPHIC_DESIGN": {
        "ALPHA", "ARTBOARD", "BALANCE", "BEZIER", "BLEED", "BLEND", "BRANDING",
        "BRUSH", "CANVAS", "CMYK", "COLLAGE", "COLOR", "CONTRAST", "CROP",
        "CURVE", "DPI", "DRAFT", "DROP", "EXPOSURE", "FADE", "FILL", "FILTER",
        "FONT", "FRAME", "GAMUT", "GLOW", "GRADIENT", "GRAIN", "GRID", "HEX",
        "HUE", "ICON", "INK", "KERNING", "LAYER", "LEADING", "LINE", "LOGO",
        "MASK", "MATTE", "MESH", "MONOCHROME", "NOISE", "OPACITY", "PALETTE",
        "PATH", "PATTERN", "PEN", "PIXEL", "PNG", "POSTER", "PPI", "PRINT",
        "PROOF", "RASTER", "RGB", "SATURATION", "SCALE", "SERIF", "SHADE",
        "SHADOW", "SHAPE", "SLICE", "STAMP", "STROKE", "SVG", "SWATCH",
        "TEXTURE", "TINT", "TONE", "TRACE", "TRIM", "TYPOGRAPHY", "VECTOR",
    },
    "PROGRAMMING": {
        "ALGORITHM", "API", "ARGUMENT", "ARRAY", "ASYNC", "AWAIT", "BINARY",
        "BOOLEAN", "BREAK", "BUG", "BYTE", "CALLBACK", "CHAR", "CLASS",
        "CLOSURE", "CODE", "COMPILE", "CONSTANT", "DEBUG", "DICT", "ELIF",
        "ELSE", "ENUM", "ERROR", "EVAL", "EXCEPTION", "FALSE", "FLOAT",
        "FOR", "FUNCTION", "GIT", "HASH", "HEAP", "IDE", "IMPORT", "INTEGER",
        "ITERATOR", "JSON", "LAMBDA", "LINT", "LIST", "LOGIC", "LOOP",
        "MACRO", "MAIN", "MAP", "MERGE", "METHOD", "MODULE", "MUTEX", "NULL",
        "OBJECT", "OOP", "OPERATOR", "PACKAGE", "PARSE", "PATCH", "PIPE",
        "POINTER", "PRINT", "PYTHON", "QUEUE", "RECURSION", "REGEX", "REPO",
        "RETURN", "RUST", "SCOPE", "SELF", "SET", "SLICE", "SORT", "STACK",
        "STRING", "SYNTAX", "TEST", "THREAD", "THROW", "TRUE", "TRY", "TUPLE",
        "TYPE", "VARIABLE", "VOID", "WHILE", "YIELD",
    },
    "DATABASE": {
        "ACID", "AGGREGATE", "ALIAS", "ALTER", "AUDIT", "BACKUP", "BLOB",
        "CASCADE", "CHAR", "CHECK", "CLOB", "COLUMN", "COMMIT", "CONSTRAINT",
        "COUNT", "CREATE", "CRUD", "CURSOR", "DATABASE", "DATE", "DBMS",
        "DELETE", "DISTINCT", "DROP", "ENTITY", "FETCH", "FIELD", "FOREIGN",
        "GRANT", "GROUP", "HAVING", "HEAP", "INDEX", "INNER", "INSERT",
        "JOIN", "KEY", "LIMIT", "LOCK", "LOG", "MERGE", "MIGRATE", "MYSQL",
        "NORMALIZE", "NOSQL", "NULL", "ORDER", "OUTER", "PAGE", "POSTGRES",
        "PRIMARY", "QUERY", "RECORD", "REDIS", "RELATION", "ROLLBACK", "ROW",
        "SCAN", "SCHEMA", "SEED", "SELECT", "SHARD", "SORT", "SQL", "STORE",
        "SUM", "SYNC", "TABLE", "TRIGGER", "TUPLE", "UNION", "UNIQUE",
        "UPDATE", "VIEW", "WHERE", "WRITE",
    },
    "COMPUTER": {
        "ADAPTER", "ALU", "APP", "AUDIO", "BATTERY", "BIOS", "BOOT", "BUS",
        "CACHE", "CHIP", "CHIPSET", "CLOCK", "CLOUD", "COOLER", "CORE",
        "CPU", "CTRL", "DATA", "DESKTOP", "DEVICE", "DISK", "DISPLAY",
        "DRIVE", "DRIVER", "FILE", "FIRMWARE", "FLASH", "FOLDER", "GPU",
        "GUI", "HARDWARE", "HEAT", "HEATSINK", "HOST", "ICON", "INPUT",
        "IRQ", "KERNEL", "KEY", "KEYBOARD", "LAPTOP", "LINUX", "LOAD",
        "LOGIN", "MACOS", "MEMORY", "MODEM", "MONITOR", "MOUSE", "NANO",
        "NODE", "NVME", "OS", "OUTPUT", "PATH", "PC", "PCI", "PCIE",
        "POWER", "PRINT", "PROCESS", "PROCESSOR", "RAM", "REGISTER", "ROM",
        "ROOT", "SATA", "SCAN", "SCREEN", "SHELL", "SLEEP", "SLOT",
        "SOFTWARE", "SSD", "STORAGE", "SUDO", "SYSTEM", "TASK", "TEMP",
        "TERMINAL", "UNIX", "USB", "USER", "VIRUS", "VOLT", "WATT", "WEB",
        "WINDOWS", "ZIP",
    },
}

# Boss challenges grouped by difficulty tier (Tier 1 = Wave 5, Tier 2 = Wave 10, Tier 3+ = Wave 15+)
# Each entry has a list of (sentence, keyword_in_sentence) pairs.
# Completing each sentence's keyword damages the Boss Ant by 1 HP.
BOSS_TIERS = {
    1: [
        [
            ("Check the local router link.", "ROUTER"),
            ("Block the rogue packet now.", "PACKET"),
        ],
        [
            ("Clean up the main layout.", "LAYOUT"),
            ("Test every button state.", "BUTTON"),
        ],
        [
            ("Write clean python code.", "PYTHON"),
            ("Fix the loop logic fast.", "LOGIC"),
        ],
        [
            ("Query the user table now.", "TABLE"),
            ("Save the fresh backup.", "BACKUP"),
        ],
    ],
    2: [
        [
            ("Inspect the active firewall rules.", "FIREWALL"),
            ("Trace the subnet gateway path.", "GATEWAY"),
            ("Encrypt the tunnel protocol.", "PROTOCOL"),
        ],
        [
            ("Refine the mobile wireframe flow.", "WIREFRAME"),
            ("Adjust color contrast ratios.", "CONTRAST"),
            ("Export the final prototype.", "PROTOTYPE"),
        ],
        [
            ("Refactor the async function call.", "FUNCTION"),
            ("Resolve the runtime exception.", "EXCEPTION"),
            ("Commit the tested module.", "MODULE"),
        ],
        [
            ("Normalize the relational schema.", "SCHEMA"),
            ("Index the primary foreign key.", "INDEX"),
            ("Commit the atomic transaction.", "COMMIT"),
        ],
    ],
    3: [
        [
            ("Configure secure dynamic routing across every VLAN.", "VLAN"),
            ("Monitor network bandwidth and mitigate latency spikes.", "BANDWIDTH"),
            ("Verify encrypted certificate handshakes on the server.", "SERVER"),
            ("Isolate compromised endpoints before they breach.", "ENDPOINTS"),
        ],
        [
            ("Synchronize concurrent threads inside the memory heap.", "THREADS"),
            ("Validate recursive algorithm bounds before deployment.", "RECURSIVE"),
            ("Optimize binary payload parsing across worker queues.", "BINARY"),
            ("Execute automated regression suites on the repository.", "REPOSITORY"),
        ],
        [
            ("Partition distributed shards across cluster nodes.", "SHARDS"),
            ("Replicate persistent storage volumes without data loss.", "STORAGE"),
            ("Audit database triggers and enforce strict constraints.", "CONSTRAINTS"),
            ("Rollback corrupted records to restore system integrity.", "ROLLBACK"),
        ],
    ],
}


# Long multi-word IT phrases for late Story bosses (Tier 4)
BOSS_LONG_PHRASES = [
    ("Deploy the containerized microservice behind a load balancer.", "MICROSERVICE"),
    ("Rotate expired access tokens across every authentication server.", "TOKENS"),
    ("Profile slow database queries and add a composite index.", "COMPOSITE"),
    ("Cache static assets on the content delivery network edge.", "NETWORK"),
    ("Sanitize user input to stop injection attacks on the login form.", "INJECTION"),
    ("Merge the feature branch after the pipeline passes every check.", "PIPELINE"),
    ("Design an accessible interface with clear focus states.", "ACCESSIBLE"),
    ("Compress the vector artwork without losing gradient detail.", "GRADIENT"),
    ("Schedule nightly incremental backups to offsite cloud storage.", "INCREMENTAL"),
    ("Patch the kernel firmware before the next maintenance window.", "FIRMWARE"),
    ("Encrypt sensitive records at rest with rotating master keys.", "ENCRYPT"),
    ("Benchmark the sorting algorithm against a million random integers.", "BENCHMARK"),
]

# Level 20 ultimate Final Boss: the Queen of the Swarm
FINAL_BOSS_PHRASES = [
    ("The queen ant awakens beneath the matcha mug.", "QUEEN"),
    ("Compile every lesson learned across twenty levels.", "COMPILE"),
    ("Route each keystroke through a flawless typing protocol.", "PROTOCOL"),
    ("Normalize the chaos and commit the final transaction.", "TRANSACTION"),
    ("Debug the swarm logic one recursive call at a time.", "RECURSIVE"),
    ("Render a clean desk with crisp vector precision.", "VECTOR"),
    ("Firewall the mug against every invading packet.", "FIREWALL"),
    ("Refactor the colony into a single defeated object.", "REFACTOR"),
    ("Scale the interface so focus never breaks again.", "INTERFACE"),
    ("Backup the victory to persistent cloud storage.", "PERSISTENT"),
    ("Terminate the queen process with a final keystroke.", "TERMINATE"),
    ("Sip the matcha and ship the assignment on time.", "ASSIGNMENT"),
]


def story_boss_sentence_count(level: int) -> int:
    """Number of sentences (= boss HP) for a Story level boss. L1=2 ... L13+=8, Final L20=12."""
    level = max(1, min(20, level))
    if level >= 20:
        return len(FINAL_BOSS_PHRASES)
    return min(8, 2 + (level - 1) // 2)


def pick_story_boss(level: int) -> list[tuple[str, str]]:
    """Returns (sentence, keyword) pairs for the Giant Boss Ant ending Story level `level`."""
    if level >= 20:
        return list(FINAL_BOSS_PHRASES)

    count = story_boss_sentence_count(level)
    t1 = [p for g in BOSS_TIERS[1] for p in g]
    t2 = [p for g in BOSS_TIERS[2] for p in g]
    t3 = [p for g in BOSS_TIERS[3] for p in g]
    t4 = list(BOSS_LONG_PHRASES)

    if level <= 4:
        tiers = [t1, t2]
    elif level <= 9:
        tiers = [t2, t1, t3]
    elif level <= 14:
        tiers = [t3, t2, t4]
    else:
        tiers = [t4, t3, t2]

    picked: list[tuple[str, str]] = []
    used: set[str] = set()
    for pool in tiers:
        cands = [p for p in pool if p[0] not in used]
        random.shuffle(cands)
        for pair in cands:
            if len(picked) >= count:
                break
            picked.append(pair)
            used.add(pair[0])
        if len(picked) >= count:
            break
    return picked


def pick_random_word(
    category: str, exclude: set[str] | None = None, max_len: int | None = None
) -> str:
    pool = list(WORD_BANKS.get(category, WORD_BANKS["COMPUTER"]))
    if max_len is not None:
        short = [w for w in pool if len(w) <= max_len]
        if short:
            pool = short
    if exclude:
        filtered = [w for w in pool if w not in exclude]
        if filtered:
            pool = filtered
    return random.choice(pool)


def pick_boss_challenge(boss_number: int) -> list[tuple[str, str]]:
    """
    Returns a list of (sentence, keyword) tuples for the given boss encounter
    (boss_number=1 at wave 5, 2 at wave 10, etc.).
    Scales length and vocabulary difficulty as boss_number increases.
    """
    tier = min(3, max(1, boss_number))
    base_sentences = list(random.choice(BOSS_TIERS[tier]))

    # For Boss 4+ (Wave 20+), append extra sentences from Tier 3 so boss HP and paragraph keep growing
    if boss_number > 3:
        extra_pool = [pair for group in BOSS_TIERS[3] for pair in group]
        used = {s for s, _ in base_sentences}
        candidates = [p for p in extra_pool if p[0] not in used]
        random.shuffle(candidates)
        extra_needed = min(len(candidates), boss_number - 3)
        base_sentences.extend(candidates[:extra_needed])

    return base_sentences