"""Demo: Agent Planning Trace with SIE Serverless LLM.

Shows the LLM planner making tool selection decisions in real-time.
Requires SIE_API_KEY and small budget ($0.10 sufficient for one case).

Usage:
    # Set API key
    export SIE_API_KEY=your_key_here
    
    # Run demo (costs ~$0.02-0.05)
    cd apps/daava
    PYTHONPATH=..:../..:../../starter_kit uv run --with sie-sdk==0.11.1 \
        python scripts/demo_agent_planning.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
REPO = APP.parent.parent
sys.path[:0] = [str(REPO), str(REPO / "starter_kit")]

from apps.daava.backend.agent.planner import run_agent_claim
from apps.daava.backend.agent.sie_planner import SIEServerlessPlanner
from apps.daava.backend.engine.pipeline import Daava
from apps.daava.backend.ingestion.world import load_world
from apps.daava.backend.sie.client import SIE
from apps.daava.backend.sie.spend import SpendMeter


def print_planning_trace(trace: dict) -> None:
    """Extract and display agent planning steps clearly."""
    print("\n" + "="*80)
    print("AGENT PLANNING TRACE")
    print("="*80)
    
    plan_steps = [s for s in trace["steps"] if s["kind"] == "plan"]
    tool_steps = [s for s in trace["steps"] if s["kind"] == "tool"]
    
    for i, step in enumerate(plan_steps, 1):
        print(f"\n📋 Planning Step {i}")
        print(f"   Model: {step.get('meta', {}).get('model', 'N/A')}")
        print(f"   Time: {step.get('ms', 0):.1f}ms")
        print(f"   Cost: ${step.get('usd', 0):.5f}")
        
        output = step.get("output", {})
        tool_calls = output.get("tool_calls", [])
        
        if tool_calls:
            print(f"\n   🤖 Agent decided to call {len(tool_calls)} tool(s):")
            for tc in tool_calls:
                print(f"      → {tc['name']}")
                if tc.get('input'):
                    args = json.loads(tc['input']) if isinstance(tc['input'], str) else tc['input']
                    print(f"        Args: {json.dumps(args, indent=10)[:200]}")
        
        text = output.get("text", "").strip()
        if text:
            print(f"\n   💭 Agent reasoning: {text[:300]}")
    
    print(f"\n📊 Summary:")
    print(f"   Planning calls: {len(plan_steps)}")
    print(f"   Tools executed: {len(tool_steps)}")
    print(f"   Total cost: ${trace.get('usd', 0):.5f}")
    print(f"   Status: {trace.get('status', 'unknown')}")
    print("="*80 + "\n")


def main() -> int:
    # Check for API key
    api_key = os.environ.get("SIE_API_KEY", "")
    if not api_key:
        print("❌ ERROR: SIE_API_KEY environment variable required")
        print("\nSet it with: export SIE_API_KEY=your_key_here")
        return 1
    
    print("🚀 Daava Agent Planning Demo")
    print("="*80)
    
    # Demo case: Hinglish claim
    demo_text = "crunchy bites bada pack 60 peti"
    sender = "+91-98765-43210"  # Sharma Kirana Store
    
    print(f"\n📥 Input Message:")
    print(f"   Text: '{demo_text}'")
    print(f"   Sender: {sender}")
    print(f"   Language: Hinglish")
    
    # Setup
    print("\n⚙️  Setting up Daava engine...")
    world = load_world(APP / "data")
    daava = Daava(world, SIE(), use_rerank=False)
    meter = SpendMeter(budget_usd=0.5)  # $0.50 budget (overkill for one case)
    planner = SIEServerlessPlanner(api_key=api_key, meter=meter)
    
    print(f"   ✓ World loaded ({len(world.skus)} SKUs, {len(world.parties)} parties)")
    print(f"   ✓ Budget: ${meter.budget_usd:.2f}")
    print(f"   ✓ Planner: {planner.model}")
    
    # Run agent
    print("\n🤖 Running agent with LLM planner...")
    print("   (This will make real SIE API calls and cost ~$0.02-0.05)")
    
    result = run_agent_claim(
        daava,
        demo_text,
        sender_phone=sender,
        received_on="2026-12-05",
        mode="sie-serverless",
        serverless_planner=planner,
    )
    
    # Show results
    print("\n✅ Agent execution complete!")
    print(f"   Status: {result['status']}")
    print(f"   Total cost: ${result['spend_usd']:.5f}")
    
    # Display planning trace
    print_planning_trace(result["trace"])
    
    # Show final outcome
    dossier = result.get("dossier")
    if dossier:
        print("📋 Claim Dossier:")
        print(f"   Party: {dossier.get('party', {}).get('name', 'N/A')}")
        print(f"   SKU: {dossier.get('sku', {}).get('name', 'N/A')}")
        print(f"   Quantity: {dossier.get('claimed_qty', 0)} cases")
        print(f"   Amount: ₹{dossier.get('amount', 0)}")
        print(f"   Approval: {dossier.get('approval_level', 'N/A')}")
    
    reply = result.get("reply")
    if reply:
        print(f"\n💬 Reply Message:")
        print(f"   Language: {reply.get('language', 'N/A')}")
        print(f"   Text: {reply.get('text', 'N/A')[:200]}")
    
    # Save trace
    out_file = APP / "evals" / "results" / "agent_planning_demo_trace.json"
    out_file.write_text(json.dumps(result, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"\n💾 Full trace saved to: {out_file.relative_to(REPO)}")
    
    print("\n" + "="*80)
    print("✅ Demo complete!")
    print(f"💰 Spent: ${result['spend_usd']:.5f} of ${meter.budget_usd:.2f}")
    print("="*80)
    
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Demo interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
