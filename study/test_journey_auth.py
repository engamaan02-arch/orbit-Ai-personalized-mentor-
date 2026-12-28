"""Comprehensive acceptance tests for Complete Student Journey (A–T) & Auth Addendum.

Covers:
- Email registration, duplicate email (case-insensitive), password validation,
  invite-only/open/disabled modes, zero staff escalation.
- Email verification token (single-use, expiry, resend cooldown) & password reset.
- Login via email or legacy username, remember me, logout, session isolation.
- Resumable 7-step onboarding & legacy user preservation.
- Full canonical chapter confidence matrix (unanswered NEVER stored as 0%,
  distinct not_studied / unsure / explicit 0%).
- Confidence-driven adaptive difficulty (high-confidence NEVER skipped,
  strong low-conf steps up, repeated high-conf misses probe foundations).
- Family independence, insufficient evidence, proficiency bands & calibration.
- Baseline report -> atomic StudyPlan roadmap confirmation.
- Continue Learning orchestrator & active assessment protection.
- Multidimensional NEET Question Quality Intelligence rubric & approval gates.
"""

from __future__ import annotations

import json
import re
from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from intelligence.quality_intelligence import (
    eligibility_for_row,
    provisional_tier,
    subject_quality_flags,
)
from study import auth_service, journey_service
from study.models import (
    AccountSecurity,
    Attempt,
    ChapterConfidence,
    Concept,
    EmailToken,
    Profile,
    Question,
    StudentOnboarding,
    StudyPlan,
    SyllabusNode,
    SyllabusVersion,
)


def _seed_canonical_syllabus(
    actor: User, code: str = "nmc-2026-test"
) -> tuple[SyllabusVersion, list[SyllabusNode]]:
    ver = SyllabusVersion.objects.create(
        code=code,
        exam="NEET UG",
        title="NMC NEET 2026 Provisional",
        organization="NMC",
        year=2026,
        state="Provisional",
        url="https://www.nmc.org.in/",
        expected_units=3,
        checksum="a" * 64,
        digest="b" * 64,
        imported_by=actor,
    )
    chapters = []
    for subj, ch_name, cid, cname, strand in [
        ("Physics", "Current Electricity", "ohm", "Ohm's Law", ""),
        ("Chemistry", "Stoichiometry", "mole", "Mole Concept", "Physical"),
        ("Biology", "Cell Unit of Life", "cell", "Cell Organelles", "Botany"),
    ]:
        c_obj, _ = Concept.objects.get_or_create(
            code=cid,
            defaults={
                "subject": subj,
                "chapter": ch_name,
                "name": cname,
                "version": "demo-v1",
                "task": f"Practice {cname}",
            },
        )
        s_node = SyllabusNode.objects.create(
            version=ver,
            code=f"s-{cid}",
            kind="Subject",
            name=subj,
            subject=subj,
            review="Candidate",
        )
        u_node = SyllabusNode.objects.create(
            version=ver,
            code=f"u-{cid}",
            kind="Unit",
            name=f"Unit {ch_name}",
            subject=subj,
            parent=s_node,
            review="Candidate",
        )
        ch_node = SyllabusNode.objects.create(
            version=ver,
            code=f"ch-{cid}",
            kind="Chapter",
            name=ch_name,
            subject=subj,
            parent=u_node,
            grade=11,
            strand=strand,
            review="Candidate",
        )
        t_node = SyllabusNode.objects.create(
            version=ver,
            code=f"t-{cid}",
            kind="Topic",
            name=f"Topic {cname}",
            subject=subj,
            parent=ch_node,
            review="Candidate",
        )
        SyllabusNode.objects.create(
            version=ver,
            code=f"c-{cid}",
            kind="Concept",
            name=cname,
            subject=subj,
            parent=t_node,
            concept=c_obj,
            grade=11,
            strand=strand,
            review="Candidate",
        )
        chapters.append(ch_node)
    return ver, chapters


@override_settings(
    ORBIT_REGISTRATION_MODE="invite_only",
    ORBIT_REQUIRE_EMAIL_VERIFICATION=True,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class AuthAndInviteTests(TestCase):
    def setUp(self):
        auth_service.reset_rate_limits()
        self.staff = User.objects.create_user(
            "staff1", password="StaffPassword!99", is_staff=True
        )
        self.legacy = User.objects.create_user(
            "legacy_student", password="LegacyPassword!99"
        )
        Profile.objects.create(user=self.legacy, name="Legacy", minutes=60)

    def test_public_entry_and_legal_pages(self):
        for name in (
            "welcome",
            "privacy",
            "terms",
            "login",
            "register",
            "forgot_password",
        ):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, name)
            self.assertNotContains(r, "testimonial", status_code=200)

    def test_invite_only_registration_and_no_role_escalation(self):
        # Missing invite rejected
        r = self.client.post(
            reverse("register"),
            {
                "full_name": "Test Student",
                "email": "New.Student@Example.com",
                "password": "StrongPassword!123",
                "password_confirm": "StrongPassword!123",
                "accept_policies": "1",
                "is_staff": "1",  # must be ignored!
                "is_superuser": "1",
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "invite code is required")

        # Issue valid invite bound to normalized email
        inv, raw_code = auth_service.create_invite(
            created_by=self.staff,
            label="Pilot",
            allowed_email="new.student@example.com",
        )
        # Raw code is NEVER stored in DB
        self.assertNotEqual(inv.code_hash, raw_code)
        self.assertEqual(len(inv.code_hash), 64)

        # Wrong email rejected
        r_wrong = self.client.post(
            reverse("register"),
            {
                "invite_code": raw_code,
                "full_name": "Wrong Email",
                "email": "other@example.com",
                "password": "StrongPassword!123",
                "password_confirm": "StrongPassword!123",
                "accept_policies": "1",
            },
        )
        self.assertContains(r_wrong, "reserved for another email")

        # Valid registration succeeds & queues verification mail
        r_ok = self.client.post(
            reverse("register"),
            {
                "invite_code": raw_code,
                "full_name": "Test Student",
                "email": "New.Student@Example.com",
                "password": "StrongPassword!123",
                "password_confirm": "StrongPassword!123",
                "accept_policies": "1",
                "is_staff": "1",
            },
        )
        self.assertRedirects(r_ok, reverse("verify_email_notice"))
        user = User.objects.get(email="new.student@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(len(mail.outbox), 1)
        sec = AccountSecurity.objects.get(user=user)
        self.assertEqual(sec.normalized_email, "new.student@example.com")
        self.assertFalse(sec.email_verified)

        # Resend cooldown enforced
        r_cd = self.client.post(reverse("verify_email_resend"))
        self.assertRedirects(r_cd, reverse("verify_email_notice"))
        self.assertEqual(len(mail.outbox), 1)

        # Extract token from mail, verify email, confirm single-use
        m = re.search(r"/verify-email/([^/\s]+)/", mail.outbox[0].body)
        self.assertIsNotNone(m)
        tok = m.group(1)
        r_ver = self.client.get(reverse("verify_email_token", kwargs={"token": tok}))
        self.assertRedirects(
            r_ver, reverse("onboarding_home"), fetch_redirect_response=False
        )
        sec.refresh_from_db()
        self.assertTrue(sec.email_verified)

        # Reusing same token fails
        r_reuse = self.client.get(reverse("verify_email_token", kwargs={"token": tok}))
        self.assertEqual(r_reuse.status_code, 400)

        # Reuse invite rejected
        self.client.logout()
        inv2_try = self.client.post(
            reverse("register"),
            {
                "invite_code": raw_code,
                "full_name": "Second",
                "email": "second@example.com",
                "password": "StrongPassword!123",
                "password_confirm": "StrongPassword!123",
                "accept_policies": "1",
            },
        )
        self.assertContains(inv2_try, "invalid or has already been used")

        # Duplicate email rejected (case-insensitive) even with fresh invite
        _, raw_code2 = auth_service.create_invite(created_by=self.staff, label="Dup")
        r_dup = self.client.post(
            reverse("register"),
            {
                "invite_code": raw_code2,
                "full_name": "Dup",
                "email": "NEW.STUDENT@example.com",
                "password": "StrongPassword!123",
                "password_confirm": "StrongPassword!123",
                "accept_policies": "1",
            },
        )
        self.assertContains(r_dup, "already exists")

    def test_expired_token_and_password_reset_and_email_login(self):
        with override_settings(ORBIT_REGISTRATION_MODE="open"):
            user = auth_service.register_student(
                full_name="Asha",
                email="asha@example.com",
                password="StrongPassword!123",
                password_confirm="StrongPassword!123",
                accept_policies=True,
            )
        # Expired verify token rejected
        raw = auth_service.issue_email_token(user, "verify")
        EmailToken.objects.filter(user=user, purpose="verify").update(
            expires_at=timezone.now() - timedelta(minutes=5)
        )
        with self.assertRaises(ValidationError):
            auth_service.consume_email_token(raw, "verify")

        # Forgot password sends generic response for both existing & nonexistent
        mail.outbox.clear()
        r_no = self.client.post(
            reverse("forgot_password"), {"email": "nobody@example.com"}
        )
        self.assertEqual(r_no.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
        r_yes = self.client.post(
            reverse("forgot_password"), {"email": "asha@example.com"}
        )
        self.assertEqual(r_yes.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        m = re.search(r"/reset-password/([^/\s]+)/", mail.outbox[0].body)
        reset_tok = m.group(1)

        r_reset = self.client.post(
            reverse("reset_password_token", kwargs={"token": reset_tok}),
            {
                "password": "BrandNewPassword!456",
                "password_confirm": "BrandNewPassword!456",
            },
        )
        self.assertContains(r_reset, "Password updated successfully")

        # Login with EMAIL works (and remembers session when checked)
        AccountSecurity.objects.filter(user=user).update(email_verified=True)
        r_log = self.client.post(
            reverse("login"),
            {
                "username": "ASHA@example.com",
                "password": "BrandNewPassword!456",
                "remember_me": "1",
            },
        )
        self.assertRedirects(r_log, "/")
        self.assertEqual(self.client.session.get_expiry_age(), 1209600)

    def test_legacy_account_preserved_and_nonstaff_cannot_access_invites(self):
        r = self.client.post(
            reverse("login"),
            {"username": "legacy_student", "password": "LegacyPassword!99"},
        )
        self.assertRedirects(r, "/")
        self.assertEqual(self.client.get(reverse("invites")).status_code, 403)


class StudentJourneyTests(TestCase):
    def setUp(self):
        call_command("seed_demo", verbosity=0)
        self.staff = User.objects.create_user(
            "st", password="StaffPassword!99", is_staff=True
        )
        self.ver, self.chapters = _seed_canonical_syllabus(self.staff)
        self.u1 = User.objects.create_user("s1", password="StudentPassword!99")
        Profile.objects.create(user=self.u1, name="Student One", minutes=120)
        self.u2 = User.objects.create_user("s2", password="StudentPassword!99")
        Profile.objects.create(user=self.u2, name="Student Two", minutes=60)
        self.client.force_login(self.u1)

    def test_onboarding_autosave_resume_and_confidence_invariants(self):
        # Step 1: profile
        r1 = self.client.post(
            reverse("onboarding_profile"),
            {
                "name": "Amaan",
                "exam_year": "2027",
                "class_status": "Class 12",
                "language": "Hinglish",
                "target": "650",
            },
        )
        self.assertRedirects(r1, reverse("onboarding_availability"))
        ob = StudentOnboarding.objects.get(user=self.u1)
        self.assertEqual(ob.current_step, 2)

        # Resume after logout routes straight back to step 2
        self.client.logout()
        self.client.force_login(self.u1)
        self.assertRedirects(
            self.client.get(reverse("onboarding_home")),
            reverse("onboarding_availability"),
        )

        # Step 2: availability
        self.assertRedirects(
            self.client.post(
                reverse("onboarding_availability"),
                {
                    "minutes": "180",
                    "weekly_days": "6",
                    "session_minutes": "45",
                    "break_minutes": "10",
                },
            ),
            reverse("onboarding_confidence"),
        )

        # CRITICAL C: Unanswered confidence is NOT 0%!
        summ = journey_service.confidence_summary(self.u1, self.ver)
        self.assertEqual(summ["total"], 3)
        self.assertEqual(summ["completed"], 0)
        for row in summ["rows"]:
            self.assertEqual(row["status"], "unanswered")
            self.assertIsNone(row["confidence"])

        # Cannot confirm incomplete matrix
        r_inc = self.client.post(
            reverse("onboarding_confidence"), {"action": "confirm"}
        )
        self.assertEqual(r_inc.status_code, 200)
        self.assertFalse(
            StudentOnboarding.objects.get(user=self.u1).confidence_confirmed_at
        )

        # Rate explicitly: Physics 90%, Chemistry explicit 0%, Biology not_studied (confidence MUST stay None)
        p_ch, c_ch, b_ch = self.chapters[0], self.chapters[1], self.chapters[2]
        for node, status, val in [
            (p_ch, "rated", 90),
            (c_ch, "rated", 0),
            (b_ch, "not_studied", None),
        ]:
            resp = self.client.post(
                reverse("save_confidence_api"),
                data=json.dumps(
                    {
                        "version": self.ver.code,
                        "node_id": node.pk,
                        "status": status,
                        "confidence": val,
                    }
                ),
                content_type="application/json",
            )
            self.assertEqual(resp.status_code, 200, resp.content)
            self.assertTrue(resp.json()["ok"])

        self.assertEqual(
            ChapterConfidence.objects.get(user=self.u1, node=c_ch).confidence, 0
        )
        self.assertIsNone(
            ChapterConfidence.objects.get(user=self.u1, node=b_ch).confidence
        )

        # Confirm matrix -> Step 4 diagnostic blueprint
        r_conf = self.client.post(
            reverse("onboarding_confidence"), {"action": "confirm"}
        )
        self.assertRedirects(r_conf, reverse("onboarding_diagnostic"))

        # CRITICAL D: High-confidence chapter (Physics 90%) is NOT skipped!
        plan = journey_service.build_chapter_blueprint_plan(self.u1, self.ver, "Demo")
        phy_entry = next(e for e in plan["entries"] if e["subject"] == "Physics")
        self.assertEqual(phy_entry["strategy"]["min_items"], 1)
        self.assertIn("L3", phy_entry["strategy"]["target_tiers"])
        self.assertTrue(phy_entry["has_eligible_inventory"])

    def test_adaptive_difficulty_calibration_and_family_independence(self):
        # E: high confidence + repeated misses -> prerequisite investigation
        ev_down = journey_service.adaptive_next_difficulty(
            chapter_status="rated",
            chapter_confidence=90,
            last_correct=False,
            last_tier="L3",
            recent_misses=2,
        )
        self.assertEqual(ev_down["action"], "prerequisite_investigation")
        self.assertEqual(ev_down["next_tier"], "L1")

        # F: low confidence + strong answer -> step up difficulty
        ev_up = journey_service.adaptive_next_difficulty(
            chapter_status="rated",
            chapter_confidence=25,
            last_correct=True,
            last_tier="L1",
            recent_misses=0,
        )
        self.assertEqual(ev_up["action"], "step_up_verification")
        self.assertEqual(ev_up["next_tier"], "L2")

        # I & J: Single family CANNOT establish proficiency or calibration
        prof1 = journey_service.estimate_chapter_proficiency(
            independent_count=3,
            correct_count=3,
            families=1,
            delayed_passed=0,
            has_eligible_inventory=True,
        )
        self.assertEqual(prof1["band"], "Insufficient evidence")
        calib1 = journey_service.calibrate_confidence("rated", 90, 3, 0, families=1)
        self.assertEqual(calib1["code"], "insufficient")

        # Multi-family overconfidence detected
        calib2 = journey_service.calibrate_confidence("rated", 90, 2, 0, families=2)
        self.assertEqual(calib2["code"], "overconfidence")

        # Immediate success without delayed check != Demonstrated proficiency
        prof2 = journey_service.estimate_chapter_proficiency(
            independent_count=2,
            correct_count=2,
            families=2,
            delayed_passed=0,
            has_eligible_inventory=True,
        )
        self.assertEqual(prof2["band"], "Retention not yet verified")

        # With delayed pass -> Demonstrated proficiency
        prof3 = journey_service.estimate_chapter_proficiency(
            independent_count=3,
            correct_count=3,
            families=3,
            delayed_passed=1,
            has_eligible_inventory=True,
        )
        self.assertEqual(prof3["band"], "Demonstrated proficiency")

    def test_baseline_roadmap_isolation_and_continue_learning(self):
        # Cross-user isolation: u2 sees 0 confidence ratings even after u1 saves
        journey_service.save_chapter_confidence(
            user=self.u1,
            version=self.ver,
            node=self.chapters[0],
            status="rated",
            confidence=80,
        )
        self.assertEqual(
            journey_service.confidence_summary(self.u2, self.ver)["completed"], 0
        )

        # Baseline page renders & marks step 5 -> Roadmap preview -> Atomic StudyPlan confirm
        self.assertEqual(self.client.get(reverse("baseline_report")).status_code, 200)
        self.assertRedirects(
            self.client.post(reverse("baseline_report")), reverse("onboarding_roadmap")
        )
        self.assertEqual(
            self.client.get(reverse("onboarding_roadmap")).status_code, 200
        )
        self.assertRedirects(self.client.post(reverse("onboarding_roadmap")), "/")
        self.assertEqual(
            StudyPlan.objects.filter(user=self.u1, workspace="Demo").count(), 1
        )
        self.assertEqual(
            StudyPlan.objects.filter(user=self.u2, workspace="Demo").count(), 0
        )

        # Continue learning prioritizes unfinished Attempt immediately
        q = Question.objects.filter(demo=True).first()
        att = Attempt.objects.create(
            user=self.u1,
            workspace="Demo",
            question=q,
            family=q.family,
            option_order=[0, 1, 2, 3],
        )
        rec = journey_service.continue_learning(self.u1, "Demo")
        self.assertEqual(rec["kind"], "resume_attempt")
        self.assertEqual(rec["url"], f"/quiz/{att.pk}/")

    def test_quality_intelligence_approval_gates(self):
        tier, _ = provisional_tier(
            difficulty="Medium",
            q_type="conceptual",
            stem="Standard question stem",
            skill="",
            numerical=False,
        )
        self.assertEqual(tier, "L2")
        flags = subject_quality_flags(
            "Physics",
            "Find current in 2 ohm with 4 V",
            ["2", "2", "3", "4"],
            "Short",
            "numerical",
        )
        self.assertIn("duplicate_options", flags)
        self.assertIn("thin_explanation", flags)
        self.assertEqual(
            eligibility_for_row(
                state="Pending",
                purpose="Diagnostic",
                tier="L2",
                flags=[],
                is_stub=False,
            ),
            ["Guided learning", "Foundation practice"],
        )
        self.assertIn(
            "Standard independent assessment",
            eligibility_for_row(
                state="Approved",
                purpose="Diagnostic",
                tier="L2",
                flags=[],
                is_stub=False,
            ),
        )
        self.assertEqual(
            eligibility_for_row(
                state="Approved",
                purpose="Diagnostic",
                tier="L2",
                flags=["duplicate_options"],
                is_stub=False,
            ),
            [],
        )
