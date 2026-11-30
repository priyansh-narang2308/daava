"""Daava Deterministic Financial Rules Engine.

Implements pure Python financial rules R-101 through R-104:
- R-101: Scheme Date Window and Grace Period Validation
- R-102: Primary-Purchase Volume Slab Calculation
- R-103: Duplicate Claim and Double-Deduction Prevention
- R-104: Decimal-Safe INR Payout Math and Explicit Tax Isolation
All calculations are strictly deterministic with zero LLM generation.
"""
