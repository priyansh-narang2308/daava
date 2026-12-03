"""Reply text in the sender's language (minimal DAAVA-059).

Templates only: every number comes from the dossier, never from a model.
Languages: English, Hinglish (Latin script), Hindi (Devanagari).
"""
from __future__ import annotations

from ..models.message import Language
from ..models.money import Money, fmt_inr

T = {
    "pending": {
        Language.EN: "Your {scheme} claim is ready: {sku}, {qty} cases, {amount}. It has been sent for approval; "
                     "a credit note is issued only after approval.",
        Language.HI_LATN: "Namaste! {party} ka {scheme} claim taiyaar hai: {sku}, {qty} peti, {amount}. "
                          "Ise approval ke liye bhej diya gaya hai; approval ke baad hi credit note banega.",
        Language.HI_DEVA: "नमस्ते! {party} का {scheme} क्लेम तैयार है: {sku}, {qty} पेटी, {amount}। "
                          "इसे मंज़ूरी के लिए भेज दिया गया है; मंज़ूरी के बाद ही क्रेडिट नोट बनेगा।",
    },
    "hold_date": {
        Language.EN: "Your claim for {qty} cases of {sku} is on hold: invoice {invoice} is dated {invoice_date}, "
                     "after the scheme ended on {valid_to} (circular: \"{quote}\"). Our team will review it.",
        Language.HI_LATN: "{sku} ke {qty} peti ka claim abhi hold par hai: invoice {invoice} ki date {invoice_date} hai, "
                          "jabki scheme {valid_to} ko khatam ho gayi (circular: \"{quote}\"). Team ise check karegi.",
        Language.HI_DEVA: "{sku} की {qty} पेटी का क्लेम अभी रोका गया है: इनवॉइस {invoice} की तारीख {invoice_date} है, "
                          "जबकि स्कीम {valid_to} को खत्म हो गई (सर्कुलर: \"{quote}\")। टीम इसे देखेगी।",
    },
    "hold_other": {
        Language.EN: "Your claim for {sku} is on hold for review ({codes}). Our team will get back to you.",
        Language.HI_LATN: "{sku} ka claim review ke liye hold par hai ({codes}). Team aapse baat karegi.",
        Language.HI_DEVA: "{sku} का क्लेम जांच के लिए रोका गया है ({codes})। टीम आपसे बात करेगी।",
    },
    "ask_product": {
        Language.EN: "Which product do you mean: {options}? Reply with the pack size, e.g. \"{example}\".",
        Language.HI_LATN: "{phrase} ke {n} options hain: {options}. Kaunsa wala? (jaise \"{example}\")",
        Language.HI_DEVA: "{phrase} के {n} विकल्प हैं: {options}। कौन सा वाला? (जैसे \"{example}\")",
    },
    "ask_unknown": {
        Language.EN: "Sorry, I could not tell {what} from your message. Could you write it again?",
        Language.HI_LATN: "Maaf kijiye, message se {what} samajh nahi aaya. Ek baar phir likh denge?",
        Language.HI_DEVA: "माफ़ कीजिए, संदेश से {what} समझ नहीं आया। एक बार फिर लिख देंगे?",
    },
    "no_entitlement": {
        Language.EN: "This claim does not qualify under the {scheme} ({codes}).",
        Language.HI_LATN: "Yeh claim {scheme} mein nahi aata ({codes}).",
        Language.HI_DEVA: "यह क्लेम {scheme} में नहीं आता ({codes})।",
    },
    "approved": {
        Language.EN: "Your {scheme} credit of {amount} for {qty} cases has been approved (ref {approval}). "
                     "The credit note will follow.",
        Language.HI_LATN: "Aapka {scheme} credit {amount} ({qty} peti) approve ho gaya hai (ref {approval}). "
                          "Credit note jald bhejenge.",
        Language.HI_DEVA: "आपका {scheme} क्रेडिट {amount} ({qty} पेटी) मंज़ूर हो गया है (रेफ़ {approval})। "
                          "क्रेडिट नोट जल्द भेजेंगे।",
    },
    "rejected": {
        Language.EN: "Your {scheme} claim ({claim_id}) for {sku} was declined after review.",
        Language.HI_LATN: "Aapka {scheme} claim ({claim_id}, {sku}) review ke baad decline ho gaya hai.",
        Language.HI_DEVA: "आपका {scheme} क्लेम ({claim_id}, {sku}) समीक्षा के बाद अस्वीकृत हो गया है।",
    },
}
WHAT = {"product": {Language.EN: "the product", Language.HI_LATN: "product", Language.HI_DEVA: "प्रोडक्ट"},
        "quantity": {Language.EN: "how many cases", Language.HI_LATN: "kitni peti", Language.HI_DEVA: "कितनी पेटी"},
        "shop": {Language.EN: "which shop this is for", Language.HI_LATN: "kis dukaan ka claim hai",
                 Language.HI_DEVA: "किस दुकान का क्लेम है"},
        "media": {Language.EN: "the attachment (the link expired; please send it again)",
                  Language.HI_LATN: "attachment (link expire ho gaya, phir se bhej dijiye)",
                  Language.HI_DEVA: "अटैचमेंट (लिंक की समय-सीमा खत्म हो गई, फिर से भेजिए)"},
        "voice": {Language.EN: "the voice note (no transcript arrived; please type it)",
                  Language.HI_LATN: "voice note (transcript nahi aaya, likh kar bhej dijiye)",
                  Language.HI_DEVA: "वॉइस नोट (ट्रांसक्रिप्ट नहीं आया, लिखकर भेजिए)"},
        "scheme": {Language.EN: "which trade scheme this claim belongs to",
                   Language.HI_LATN: "yeh claim kis scheme ke liye hai",
                   Language.HI_DEVA: "यह क्लेम किस स्कीम के लिए है"}}


def render(kind: str, lang: Language, **kw) -> str:
    kw = {k: (fmt_inr(v) if isinstance(v, Money) else v) for k, v in kw.items()}
    return T[kind][lang].format(**kw)


def what(key: str, lang: Language) -> str:
    return WHAT[key][lang]


# Fixed clarification texts: no user content, no amounts, no quantities. The outbound guard may let
# these through when only the guard *model* objects (see guard.check); every deterministic rule still applies.
FIXED_CLARIFICATIONS = frozenset(
    render("ask_unknown", lang, what=WHAT[w][lang]) for w in WHAT for lang in Language
    if lang in T["ask_unknown"]
)
