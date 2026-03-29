#!/usr/bin/env python3
"""
Travel Nurse Content Workflow Manager
@josiahtravelrn — TikTok AI Social Media Manager
"""

import json
import sys
import os
from datetime import datetime, date

DATA_DIR = os.path.dirname(os.path.abspath(__file__))

def load(filename):
    with open(os.path.join(DATA_DIR, filename)) as f:
        return json.load(f)

def save(filename, data):
    with open(os.path.join(DATA_DIR, filename), "w") as f:
        json.dump(data, f, indent=2)

# ─── DISPLAY HELPERS ────────────────────────────────────────────────────────

def header(text):
    print(f"\n{'─' * 50}")
    print(f"  {text}")
    print(f"{'─' * 50}")

def status_badge(status):
    badges = {
        "idea":          "[IDEA]       ",
        "scripting":     "[SCRIPTING]  ",
        "filming":       "[FILMING]    ",
        "editing":       "[EDITING]    ",
        "ready_to_post": "[READY]      ",
        "posted":        "[POSTED]     ",
        "archived":      "[ARCHIVED]   ",
    }
    return badges.get(status, f"[{status.upper()}]")

def priority_badge(priority):
    return {"high": "[!!!]", "medium": "[ ! ]", "low": "[   ]"}.get(priority, "")

# ─── COMMANDS ───────────────────────────────────────────────────────────────

def cmd_ideas(args):
    """List content ideas from content_ideas.json"""
    data = load("content_ideas.json")
    ideas = data["ideas"]

    filter_pillar = args[0] if args else None
    if filter_pillar:
        ideas = [i for i in ideas if filter_pillar.lower() in i["pillar"].lower()]

    header(f"Content Ideas ({len(ideas)} total)")
    for idea in ideas:
        print(f"  {priority_badge(idea['priority'])} [{idea['id']}] {idea['title']}")
        print(f"         Pillar: {idea['pillar']}  |  Format: {idea['format']}")
        print(f"         Hook:   \"{idea['hook']}\"")
        print()

def cmd_pipeline(args):
    """Show all posts currently in the pipeline"""
    pipeline = load("pipeline.json")
    posts = pipeline["posts"]

    if not posts:
        print("\n  Pipeline is empty. Add a post with:  python workflow.py add <idea_id>")
        return

    header("Content Pipeline")
    stages = pipeline["stages"]
    for stage in stages:
        stage_posts = [p for p in posts if p["status"] == stage]
        if stage_posts:
            print(f"\n  {status_badge(stage)}")
            for p in stage_posts:
                scheduled = f"  →  Post: {p.get('scheduled_date', 'TBD')}" if p.get("scheduled_date") else ""
                print(f"    • [{p['id']}] {p['title']}{scheduled}")

def cmd_add(args):
    """Move an idea into the pipeline: python workflow.py add <idea_id>"""
    if not args:
        print("Usage: python workflow.py add <idea_id>")
        return

    idea_id = args[0].zfill(3)
    ideas_data = load("content_ideas.json")
    pipeline = load("pipeline.json")

    idea = next((i for i in ideas_data["ideas"] if i["id"] == idea_id), None)
    if not idea:
        print(f"  Idea {idea_id} not found.")
        return

    existing = next((p for p in pipeline["posts"] if p["id"] == idea_id), None)
    if existing:
        print(f"  [{idea_id}] is already in the pipeline at stage: {existing['status']}")
        return

    post = {
        "id": idea_id,
        "title": idea["title"],
        "pillar": idea["pillar"],
        "hook": idea["hook"],
        "format": idea["format"],
        "hashtag_combo": idea["hashtag_combo"],
        "notes": idea["notes"],
        "status": "scripting",
        "scheduled_date": None,
        "posted_date": None,
        "views": None,
        "likes": None,
        "comments": None,
        "added_at": datetime.now().isoformat()
    }

    pipeline["posts"].append(post)
    save("pipeline.json", pipeline)
    print(f"\n  Added [{idea_id}] \"{idea['title']}\" → pipeline (stage: scripting)")

def cmd_advance(args):
    """Advance a post to the next stage: python workflow.py advance <id>"""
    if not args:
        print("Usage: python workflow.py advance <id>")
        return

    post_id = args[0].zfill(3)
    pipeline = load("pipeline.json")
    stages = pipeline["stages"]

    post = next((p for p in pipeline["posts"] if p["id"] == post_id), None)
    if not post:
        print(f"  Post {post_id} not found in pipeline.")
        return

    current_idx = stages.index(post["status"])
    if current_idx >= len(stages) - 1:
        print(f"  [{post_id}] is already at final stage: {post['status']}")
        return

    next_stage = stages[current_idx + 1]
    post["status"] = next_stage

    if next_stage == "posted":
        post["posted_date"] = date.today().isoformat()

    save("pipeline.json", pipeline)
    print(f"\n  [{post_id}] advanced → {status_badge(next_stage).strip()}")

def cmd_schedule(args):
    """Set a scheduled post date: python workflow.py schedule <id> <YYYY-MM-DD>"""
    if len(args) < 2:
        print("Usage: python workflow.py schedule <id> <YYYY-MM-DD>")
        return

    post_id = args[0].zfill(3)
    sched_date = args[1]
    pipeline = load("pipeline.json")

    post = next((p for p in pipeline["posts"] if p["id"] == post_id), None)
    if not post:
        print(f"  Post {post_id} not found.")
        return

    post["scheduled_date"] = sched_date
    save("pipeline.json", pipeline)
    print(f"\n  [{post_id}] scheduled for {sched_date}")

def cmd_stats(args):
    """Log or view post performance: python workflow.py stats <id> [views] [likes] [comments]"""
    pipeline = load("pipeline.json")

    if not args:
        header("Posted Content Performance")
        posted = [p for p in pipeline["posts"] if p["status"] == "posted" and p.get("views")]
        if not posted:
            print("  No performance data yet. Use: python workflow.py stats <id> <views> <likes> <comments>")
            return
        for p in posted:
            print(f"  [{p['id']}] {p['title']}")
            print(f"         Views: {p['views']:,}  |  Likes: {p['likes']:,}  |  Comments: {p['comments']:,}")
            print()
        return

    post_id = args[0].zfill(3)
    post = next((p for p in pipeline["posts"] if p["id"] == post_id), None)
    if not post:
        print(f"  Post {post_id} not found.")
        return

    if len(args) >= 4:
        post["views"] = int(args[1])
        post["likes"] = int(args[2])
        post["comments"] = int(args[3])
        save("pipeline.json", pipeline)
        print(f"\n  [{post_id}] stats saved: {post['views']:,} views / {post['likes']:,} likes / {post['comments']:,} comments")
    else:
        print(f"\n  [{post_id}] {post['title']}")
        print(f"  Views: {post.get('views', 'N/A')}  |  Likes: {post.get('likes', 'N/A')}  |  Comments: {post.get('comments', 'N/A')}")

def cmd_hashtags(args):
    """Get hashtags for a post type: python workflow.py hashtags <combo_name>"""
    data = load("hashtags.json")
    combos = data["recommended_combos"]
    sets = data["sets"]

    if not args:
        header("Hashtag Combos Available")
        for combo_name, set_names in combos.items():
            print(f"  {combo_name}: {', '.join(set_names)}")
        print("\n  Usage: python workflow.py hashtags <combo_name>")
        return

    combo_name = args[0]
    if combo_name not in combos:
        print(f"  Combo '{combo_name}' not found. Run 'python workflow.py hashtags' to see options.")
        return

    header(f"Hashtags for: {combo_name}")
    all_tags = []
    for set_name in combos[combo_name]:
        tags = sets[set_name]["tags"]
        print(f"\n  [{set_name}]")
        print("  " + "  ".join(tags))
        all_tags.extend(tags)

    print(f"\n  ── Copy-paste block ({len(all_tags)} tags) ──")
    print("  " + " ".join(all_tags))

def cmd_brands(args):
    """View brand deals and content ideas"""
    data = load("brand_deals.json")

    header("Active Brand Deals")
    for deal in data["active_deals"]:
        print(f"\n  {deal['brand']}  |  Code: {deal['code']}  ({deal['discount_offered']} off)")
        print(f"  Category: {deal['category']}")
        print(f"  Deliverables/month: {deal['deliverables_per_month']}  |  Completed: {deal['posts_completed']}")
        print(f"  Content ideas:")
        for idea in deal["content_ideas"]:
            print(f"    • {idea}")

    header("Prospective Deals (Pitch These)")
    for deal in data["prospective_deals"]:
        print(f"\n  {deal['brand']}  ({deal['category']})  [{deal['status'].upper()}]")
        print(f"  {deal['notes']}")

def cmd_posting_guide(args):
    """Show best posting times and content pillar rotation"""
    config = load("config.json")

    header("Posting Strategy Guide")
    print(f"\n  Goal: {config['posting_goals']['frequency_per_week']} posts/week")
    print(f"\n  Best days: {', '.join(config['posting_goals']['best_days'])}")
    print(f"  Best times: {', '.join(config['posting_goals']['best_times'])}")

    print(f"\n  Content Pillar Rotation (weekly):")
    pillars = config["content_pillars"]
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    for i, day in enumerate(days):
        pillar = pillars[i % len(pillars)]
        print(f"    {day:<12} →  {pillar}")

    print("\n  Brand Integration Rule: 1 in every 4 posts max. Keep it authentic.")

def cmd_help(args):
    header("@josiahtravelrn — Content Workflow CLI")
    commands = [
        ("ideas [pillar]",         "List all content ideas (optionally filter by pillar)"),
        ("pipeline",               "View all posts in the content pipeline"),
        ("add <idea_id>",          "Add an idea to the pipeline"),
        ("advance <id>",           "Advance a post to the next stage"),
        ("schedule <id> <date>",   "Set a scheduled post date (YYYY-MM-DD)"),
        ("stats [id v l c]",       "View or log post performance (views, likes, comments)"),
        ("hashtags [combo]",       "Get hashtag sets for a content type"),
        ("brands",                 "View active brand deals and content ideas"),
        ("posting-guide",          "Show weekly posting strategy and pillar rotation"),
        ("help",                   "Show this help message"),
    ]
    print()
    for cmd, desc in commands:
        print(f"  python workflow.py {cmd:<30} {desc}")
    print()

# ─── ROUTER ─────────────────────────────────────────────────────────────────

COMMANDS = {
    "ideas":         cmd_ideas,
    "pipeline":      cmd_pipeline,
    "add":           cmd_add,
    "advance":       cmd_advance,
    "schedule":      cmd_schedule,
    "stats":         cmd_stats,
    "hashtags":      cmd_hashtags,
    "brands":        cmd_brands,
    "posting-guide": cmd_posting_guide,
    "help":          cmd_help,
}

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        cmd_help([])
        sys.exit(0)

    command = args[0]
    rest = args[1:]

    if command not in COMMANDS:
        print(f"\n  Unknown command: '{command}'. Run 'python workflow.py help' for options.")
        sys.exit(1)

    COMMANDS[command](rest)
