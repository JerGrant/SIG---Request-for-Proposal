# SIG - Request for Proposal - Copilot

A lightweight AI prototype for proposal drafting in higher-ed consulting.

## What it does

SIG RFP Copilot helps turn an RFP question into a usable first draft by pulling from approved capability content and case study examples. It then reviews that draft for risk, points out where the wording may go too far, and creates a safer client-ready version for human review.

The goal is not to replace proposal teams. The goal is to make the first draft faster, more consistent, and easier to review.

## Why I built it

I built this project to reflect the kind of work this role is focused on: identifying a practical AI use case inside a consulting workflow, prototyping it quickly, and balancing speed with governance. I chose proposal drafting because it’s a real bottleneck for Sales and Delivery, and it let me show not just generation, but also source grounding, risk review, and a safer client-ready revision flow.

I hope you enjoy. 

## How it works

1. The user enters an RFP question.
2. The app finds matching approved capability and case study content.
3. It generates a first-pass draft using that source material.
4. It reviews the draft for unsupported or risky language.
5. It creates a more conservative client-ready version for external review.
6. A human reviewer makes the final call before anything is used externally.

## Main features

- RFP question intake
- service area and institution type context
- source-aware retrieval from approved materials
- AI-generated first-pass draft
- AI risk review
- recommended client-ready draft
- human review checklist
- downloadable draft outputs

## Screenshots
<img width="1688" height="1335" alt="image" src="https://github.com/user-attachments/assets/ecbba413-aeb3-4918-9189-ec03e29abc09" />

### Draft Response
<img width="1662" height="1803" alt="image" src="https://github.com/user-attachments/assets/5629e6e2-bf33-4fbe-839b-386282653c8c" />

<img width="1641" height="1853" alt="image" src="https://github.com/user-attachments/assets/b4684a57-d032-4117-a0d3-861a500b0741" />


### Review & Risk
<img width="1688" height="1778" alt="image" src="https://github.com/user-attachments/assets/5d21d4ca-3fec-4739-8814-ecfa31959d7e" />

With Detailed AI Risk Review going into much more depth.
<img width="1646" height="1874" alt="image" src="https://github.com/user-attachments/assets/3baa25e7-59b2-40bb-95ad-9604df0af636" />

## Why this matters

Proposal work is often repetitive, time-sensitive, and hard to standardize. A tool like this can help teams move faster while still keeping review and governance in place.

This prototype is meant to show how AI can support consulting work without treating generated content as final or unquestioned.

## Tech stack

- Python
- Streamlit
- OpenAI API
- python-dotenv

## Run locally

Create a virtual environment, install the dependencies, and start the app:

```bash
pip install -r requirements.txt
python -m streamlit run app.py
