import urllib.request, json, sys

BASE = "http://localhost:8000"
errors = []

def test(name, fn):
    try:
        result = fn()
        print(f"  [PASS] {name}: {result}")
    except Exception as e:
        print(f"  [FAIL] {name}: {e}")
        errors.append(name)

# 1. Health
def check_health():
    r = urllib.request.urlopen(f"{BASE}/api/health")
    d = json.loads(r.read())
    return f"v{d['version']} | model={d['model']}"
test("Health Check", check_health)

# 2. Login
TOKEN = None
def check_login():
    global TOKEN
    req = urllib.request.Request(f"{BASE}/api/login/json",
        data=json.dumps({"username":"prakash","password":"prakash"}).encode(),
        headers={"Content-Type":"application/json"}, method="POST")
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    TOKEN = d["access_token"]
    return f"user={d['user']['full_name']} role={d['user']['role']}"
test("Admin Login (prakash/prakash)", check_login)

# 3. Quick Analyze
def check_analyze():
    msg = "I have been waiting 2 hours, this is unacceptable!"
    req = urllib.request.Request(f"{BASE}/api/analyze/quick",
        data=json.dumps({"text": msg}).encode(),
        headers={"Content-Type":"application/json"}, method="POST")
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    return f"emotion={d['emotion']} frustration={d['frustration_label']} escalate={d['escalate']} priority={d.get('escalation_priority')}"
test("AI Analyze (high frustration)", check_analyze)

# 4. Calm message
def check_calm():
    msg = "Thank you for your help, much appreciated!"
    req = urllib.request.Request(f"{BASE}/api/analyze/quick",
        data=json.dumps({"text": msg}).encode(),
        headers={"Content-Type":"application/json"}, method="POST")
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    return f"emotion={d['emotion']} escalate={d['escalate']}"
test("AI Analyze (calm message)", check_calm)

# 5. Conversations
def check_convs():
    req = urllib.request.Request(f"{BASE}/api/conversations",
        headers={"Authorization": f"Bearer {TOKEN}"})
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    return f"{len(d)} conversations loaded"
test("Conversations List", check_convs)

# 6. Stats
def check_stats():
    req = urllib.request.Request(f"{BASE}/api/stats",
        headers={"Authorization": f"Bearer {TOKEN}"})
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    return f"total={d['total_conversations']} escalated={d['escalated']} resolved={d['resolved']}"
test("Admin Stats", check_stats)

# 7. Agents
def check_agents():
    req = urllib.request.Request(f"{BASE}/api/agents",
        headers={"Authorization": f"Bearer {TOKEN}"})
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    return f"{d['total']} agents, {d['online']} online"
test("Agents List", check_agents)

# 8. Create conversation
def check_create_conv():
    req = urllib.request.Request(f"{BASE}/api/conversations",
        data=json.dumps({"customer_name":"Test User","category":"Technical"}).encode(),
        headers={"Content-Type":"application/json"}, method="POST")
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    return f"id={d['conversation_id']} status={d['status']}"
test("Create Conversation", check_create_conv)

# 9. Overview
def check_overview():
    req = urllib.request.Request(f"{BASE}/api/admin/overview",
        headers={"Authorization": f"Bearer {TOKEN}"})
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    cats = list(d.get("categories",{}).keys())
    return f"categories={cats[:3]}"
test("Admin Overview", check_overview)

print()
if not errors:
    print("=" * 50)
    print("  ALL TESTS PASSED! Server is fully working.")
    print("  Open: http://localhost:8000")
    print("=" * 50)
else:
    print(f"FAILED: {errors}")
    sys.exit(1)
