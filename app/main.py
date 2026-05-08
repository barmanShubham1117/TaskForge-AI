import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator
from app.config import settings
from agents.planner_agent import create_planner_agent
from logger import get_logger

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=settings.app_description,
)
logger = get_logger(__name__)

# Sample transcript:
"""
Skilligence EdTech: So I went through the current off yesterday. Honestly, the custom setup is becoming a liability now.
Skilligence EdTech: Nothing cat catastrophic yet but we are stitching too many things manually now. refresh token rotation, session invalidation, Google login edge cases, email verification, password reset flows, all custom. Every small feature is turning into O work.
Shubham Barman: Fair Steve, but replacing O in an MVP sound risky. Why now?
Skilligence EdTech: Shbam because we are about to onboard external users at scale. Right now O is tightly coupled with backend middleware and half the front- end state management. If we wait another 3 months migration becomes worse.
Shubham Barman: That makes sense, Steve. So why clerk specifically?
Skilligence EdTech: There are a few reasons fast faster integration for reacts good session management out of the box all providers handled clean web books decent compared to zero and at our skill there.
Shubham Barman: What?
Skilligence EdTech: But honestly, our current freedom costing engineering hours or shipping speed matters
Shubham Barman: How a migration.
Skilligence EdTech: Front end wise larger than back end. Currently front end stores JWT manually exhaust interceptors attached tokens. Packet validates J using a secret. RBA comes from custom claims with clerk front end state changes completely changes APIs will validate clerk session tokens user sync mechanism needed.
Skilligence EdTech: Sham it will be minimal if we do it correctly. We'll keep our internal users table. Clerk becomes identity provider not source of business So clerk user ID maps to internal Webbook on user dot updated. Maybe Chrome reconation later.
Shubham Barman: Okay, that's
Skilligence EdTech: If uninterrupted 2 days aation, one day migration fixes, one day testing, one to two days buffer days. So roughly a week.
Shubham Barman: and active users.
Skilligence EdTech: That's the annoying part. Existing users password cannot be migrated directly because hashes are incompatible and we don't even store some oath credit properly. Simplest MVP approach ask users to login again via Google or send part reset flow. Since active user count is still low impact is manageable.
Shubham Barman: Payment Why Razer pay additionally?
Skilligence EdTech: India strive works greatly internationally but Indian cardi success rates are inconsistent. Finance team also wants UPI net banking wallets GST invases eventually. Razer Pay solves local payment system.
Shubham Barman: Are we replacing stripe entirely?
Skilligence EdTech: No, I'd strongly avoid that. I have some recommendation. Stripe for international customers, Razer Pay for Indian customers, currency based routing.
Shubham Barman: See how ugly does gateway maintenance become?
Skilligence EdTech: So it depends on architecture.
Skilligence EdTech: If we abstract payment providers now manageable right now stripe logic is directly embedded into subscription service that's the bigger problem we should introduce payment interface strip provider and razor provider then business layer doesn't care who processes payment
Shubham Barman: Subscriptions supported equally on both. Is it
Skilligence EdTech: mostly but not identically.
Skilligence EdTech: Stripe subscription APIs are much cleaner. Razer pay subscriptions work but web hooks and retrive are less elegant. For MVP, keep subscriptions simple, monthly plans only, avoid complexation logic.
Shubham Barman: Any concern around web hook reliability?
Skilligence EdTech: Yeah, biggest risk actually currently stripe web book handling is already fragile before reser pay we should add item potency event logging table retry handling signature verification cleanup otherwise duplicate payments events will create chaos
Shubham Barman: Good guess. How much effort for reserve pay integration?
Skilligence EdTech: If abstraction is done first 2 days integration, one day webbook stabilization, one day without abstraction technical depth doubles. Technically, yes.
Shubham Barman: Steve, can both initiatives happen together.
Skilligence EdTech: Strategically risky. Both O and payments touch critical flows. Login, onboarding, checkout, subscription. Doing both simultaneously increases blast radius.
Shubham Barman: Then what's sequencing?
Skilligence EdTech: I do clerk migration first stabilize for three days…
Skilligence EdTech: then razor pay because o affects every request in the platform. for clerk.
Shubham Barman: What's the roll back strategy if something went wrong?
Skilligence EdTech: Keep old JWT ation temporarily behind Dual validation for transition period. Gradual front-end roll out for Razer Pay. No migration needed. Stripe remains fallback. So payments are safer.
Shubham Barman: Is there any infra or devops changes?
Skilligence EdTech: S few clerk webbook endpoints new env webbook URLs secure signature verification update CSP settings possibly secret rotation policy cleanup Also, we should finally move secrets out of random dot random env.
Shubham Barman: One battle at a time.
Skilligence EdTech: Yes, there are five. First one is session edge cases during cler migration Second existing user confused by Third webbook race conditions. Fourth, payment reconciliation mismatches and fifth and the last sandbox versus production behavior differences in Razer Pay. Also, enter payment have more redirect weirdness than stripe.
Shubham Barman: expected outcome. If we do this, right?
Skilligence EdTech: Huge reduction in O maintenance Better payment conversion in India. Cleaner architecture for future scaling. Basically less engineering time wasted on infrastructure plumbing.
Shubham Barman: All right, put together migration plan, risk matrix, rollout phases, fallback strategy, estimated engineering effort and it's something I can show product and founders tomorrow.
Skilligence EdTech: I'll prepare migration diagram, payment abstraction proposal, phase rollout plan, user impact notes. Should have it by Yodi.
Shubham Barman: And please add monitoring requirements this time. Last time Bishop came in with hope and prayers. Exactly.
Skilligence EdTech: That was our observability strategy.
Shubham Barman: Why we are having this meeting right now?
"""


class SprintPlanRequest(BaseModel):
    transcript: str

    @field_validator("transcript")
    @classmethod
    def transcript_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("transcript must not be empty")
        return v.strip()


@app.get("/api/health")
def health_check():
    logger.info("Health check requested.")
    return {"status": "ok"}


@app.post("/api/plan-sprint")
def plan_sprint(request: SprintPlanRequest):
    logger.info("Received /api/plan-sprint request.")
    agent = create_planner_agent()
    try:
        result = agent.plan_from_transcript(request.transcript)
    except ValueError as exc:
        logger.warning(str(exc))
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.error("Unexpected error during sprint planning.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")
    logger.info("Sprint plan generated successfully.")
    return result