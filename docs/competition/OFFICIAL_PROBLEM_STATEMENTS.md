# Infer-a-Thon: Official Problem Statements
**Organizers:** Superlinked × Geek Room  
**Submission Deadline:** December 7, 2026  
**Mentoring Round:** December 12, 2026 (Shortlisted teams)  
**Final Judging Round:** December 20, 2026 (Top 5 teams per track)  

---

## Competition Overview
You have until December 7 to build an agent that does a real job from start to finish. We're looking for something technically ambitious: an agent that reads the messy stuff people actually send, makes a decision, does the work and shows you it got it right. A chatbot with a clever prompt won't get far here.

Every project must use SIE. There's no minimum number of models or capabilities. SIE offers specialist models for tasks such as speech, OCR, extraction, classification, reranking and guardrails. Use SIE Serverless, or run SIE yourself using the open-source repository (https://github.com/superlinked/sie). You can also bring the frontier LLM you like best. Mentors and team will assist (if need be) while you build. Superlinked can reuse the best projects as examples at its events in the US and India.

**SIE credits:** To start, sign up on console.superlinked.com to get $20 in credits for SIE Serverless. If your team passes the first round and wants the additional $500 in credits, file a grant request on the console's Usage page. Teams don't need to file this request to start building.

**Kiro IDE credits:** $20 in Kiro IDE credits for participants filling the RSVP form between December 3rd and December 5th.

**Mandatory README Structure:**
Every project README must begin with these four lines:
```
Workflow: whose job is this, and how is it done today?
Input: what comes in, and in what form?
Action: what does your agent produce or change?
Proof: how do you show it got it right?
```

---

## Track 1: Agentic Businesses in India

### Problem Statement
Pick a workflow that runs over WhatsApp, phone calls and paper, in more than one language, where money, rules and relationships matter. It can be B2B or B2C. Build an agent that takes what comes in and turns it into a finished transaction, or one that's ready for a person to approve, without anyone retyping anything. Mock APIs and synthetic data are fine, since we're judging the agent first. If you hook it up to something real, that counts in your favour.

### Mandatory Requirements
1. **Use Superlinked SIE.** There is no minimum number of models or capabilities.
2. **Read what people actually send:** At least THREE input formats (e.g. text, voice, photo, PDF, bank or UPI export) and TWO languages.
3. **Pull out structured records:** Typed fields such as amounts, dates, and item codes, not a paragraph of text.
4. **Match messy names and references** to the right entry in a catalogue, ledger, policy, or customer list, and show how confident it is. If it cannot find a match, it says so instead of picking one (abstain).
5. **Make the call using the rules and history** that apply to your workflow (e.g. credit, stock, policy terms, past payments), and explain why.
6. **Reply in the other person's language.**
7. **Guard model validation:** A guard model checks every message before it goes out.
8. **Human-in-the-loop approval:** Anything that commits money waits for a person to approve it.
9. **Structured output:** Produce structured JSON along with the messages it sends.

### Mandatory Demonstration Requirements
- Five cases across at least three input formats and two languages.
- One messy reference matched correctly.
- One unclear case where the agent asks instead of guessing.
- One case it holds back because of a business rule.
- The final output and messages.
- State what already exists: Name the closest product anywhere in the world, and what your agent handles that it doesn't.

### Official Examples
- **B2B:** WhatsApp order desk (Distributor matching "Maggi 12 wala box", checking stock and credit, partial fills, confirmations).
- **B2C:** Health insurance claim agent (Hospital bills, discharge summary, 40-page policy with room-rent caps and sub-limits).

---

## Track 2: Agentic Engineering

### Problem Statement
Pick a real engineering job, such as writing or migrating code, reviewing pull requests, testing, fixing CI or being on call. Build an agent that uses SIE, does the job end to end and shows that it worked. Retrieval is one option, but you don't have to use it.

### Mandatory Requirements
1. **Work on something real:** A repository of 50,000+ lines, a running system (e.g. a local kind or minikube cluster), or real history (pull requests, CI runs, issues). A toy repository with three files will not be accepted.
2. **Use Superlinked SIE.** There is no minimum number of models or capabilities. Options include retrieval, reranking, classification, extraction, guard, clustering built on SIE embeddings, image understanding, and transcription.
3. **Do things through tools:** MCP or tool calls to search, edit, run tests, patch, or open a pull request.
4. **Check its own work:** The tests pass, the build is green, or the pod is healthy. "The model said it's fixed" does not count as proof.
5. **Not break anything:** List what the agent is allowed to do, have a person approve before it changes a system or a shared branch, block destructive actions, and keep a log of what it did.

### Mandatory Demonstration Requirements
- Three real cases end to end.
- Evidence showing how the agent checked each one.
- A number you measured (e.g. with and without your SIE models, pass rate, triage accuracy, or tokens/time to diagnosis).
- One unsafe action blocked, or one case where the agent says it isn't sure.

### Official Examples
- **Build:** Code migration agent (Port real module Java->Rust, COBOL->Java, Python 2->3, function-by-function with test verification).
- **Run:** SRE incident agent (Local cluster with app, CrashLoopBackOff, OOMKilled, bad probe, root-cause extraction, proposal, repair).
