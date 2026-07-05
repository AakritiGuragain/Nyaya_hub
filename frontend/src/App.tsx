import React, { useState, useRef, useEffect } from "react";

const DEV_MODE = false;

// ─── THEME ────────────────────────────────────────────────────────────────────

interface Theme {
  bg: string;
  surface: string;       // sidebar, topbar, panels — frosted glass
  surfaceCard: string;   // collapsible cards
  surfaceMsg: string;    // user message bubble
  surfaceInput: string;  // input field
  surfaceHover: string;  // hover bg
  surfaceActive: string; // selected/active item
  text: string;
  text2: string;
  text3: string;         // muted / placeholder
  border: string;        // glass border
  borderSubtle: string;  // dividers inside panels
  accent: string;
  accentSoft: string;
  accentBorder: string;
  warn: string;
  green: string;
  red: string;
  logoBg: string;
  logoColor: string;
  disclaimerBg: string;
  disclaimerText: string;
  disclaimerBorder: string;
  dark: boolean;
}

const LIGHT: Theme = {
  bg: "linear-gradient(135deg, #eef2ff 0%, #f5f0ff 35%, #fff0f6 65%, #f0f7ff 100%)",
  surface: "rgba(255,255,255,0.72)",
  surfaceCard: "rgba(255,255,255,0.62)",
  surfaceMsg: "rgba(255,255,255,0.78)",
  surfaceInput: "rgba(255,255,255,0.78)",
  surfaceHover: "rgba(0,0,0,0.04)",
  surfaceActive: "rgba(0,0,0,0.06)",
  text: "#1A1A2E",
  text2: "#4A4A68",
  text3: "#7A7A98",
  border: "rgba(255,255,255,0.8)",
  borderSubtle: "rgba(0,0,0,0.06)",
  accent: "#5856D6",
  accentSoft: "rgba(88,86,214,0.08)",
  accentBorder: "rgba(88,86,214,0.22)",
  warn: "#E8900A",
  green: "#1EA64A",
  red: "#D93025",
  logoBg: "#1A1A2E",
  logoColor: "#FFFFFF",
  disclaimerBg: "rgba(255,243,220,0.75)",
  disclaimerText: "#7A5300",
  disclaimerBorder: "rgba(255,200,0,0.3)",
  dark: false,
};

const DARK: Theme = {
  bg: "linear-gradient(135deg, #0d0e1a 0%, #10102a 35%, #0e0d1c 65%, #0b0d1e 100%)",
  surface: "rgba(18,17,34,0.94)",
  surfaceCard: "rgba(24,23,42,0.88)",
  surfaceMsg: "rgba(42,41,70,0.88)",
  surfaceInput: "rgba(24,23,42,0.95)",
  surfaceHover: "rgba(255,255,255,0.055)",
  surfaceActive: "rgba(255,255,255,0.09)",
  text: "#EAEAF5",
  text2: "#A8A8C8",
  text3: "#6A6A90",
  border: "rgba(255,255,255,0.08)",
  borderSubtle: "rgba(255,255,255,0.055)",
  accent: "#7B79F7",
  accentSoft: "rgba(123,121,247,0.13)",
  accentBorder: "rgba(123,121,247,0.28)",
  warn: "#FF9F0A",
  green: "#30D158",
  red: "#FF453A",
  logoBg: "rgba(255,255,255,0.1)",
  logoColor: "#EAEAF5",
  disclaimerBg: "rgba(55,42,0,0.65)",
  disclaimerText: "#C8A040",
  disclaimerBorder: "rgba(200,160,64,0.3)",
  dark: true,
};

const FONT = "'Inter', ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif";
const DEVA_FONT = "'Noto Sans Devanagari', 'Mangal', 'Arial Unicode MS', sans-serif";

// ─── MOCK ─────────────────────────────────────────────────────────────────────

const MOCK_RESPONSE = {
  session_id: "00000000-0000-0000-0000-000000000001",
  reply:
    "**What you've described:**\nYou, Ram Kumar Shrestha, were terminated from TechSoft Pvt. Ltd. on Falgun 15, 2080, without written notice after 2 years of service. Your employer owes 2 months' salary and is refusing to release provident fund contributions.\n\n**Likely legal issues under Nepalese law:**\n• **Labor Act (Shram Ain), 2074 — Section 25(1):** Termination without providing the mandatory 30-day written notice period.\n• **Labor Act (Shram Ain), 2074 — Section 41:** Failure to pay salary within the stipulated monthly cycle.\n• **Social Security Act, 2074 — Section 18:** Employer refusing to release mandatory provident fund contributions.\n\n**What happens next:**\nI have all the details I need. I am now preparing your formal case documentation and legal application.",
  stage: "drafted",
  incident: {
    urgency: "URGENT",
    remaining_hadh_myad_days: 90,
    breached_rights: [
      "Labor Act (Shram Ain), 2074 — Section 25(1): Mandatory prior notice of termination — Employer terminated the employee without providing the legally required 30-day written notice period.",
      "Labor Act (Shram Ain), 2074 — Section 41: Right to timely salary payment — The employer failed to pay the employee's salary for the last 2 months, amounting to Rs. 130,000.",
      "Labor Act (Shram Ain), 2074 — Section 85: Right to provident fund — The employer is refusing to give the employee their provident fund contributions.",
      "Muluki Civil Code (Muluki Dewani Sanhita), 2074 — Section 56: Right to contractual payment — Failure to pay salary and PF constitutes a breach of the employment contract.",
      "Social Security Act (Samajik Suraksha Ain), 2074 — Section 18: Mandatory SSF contribution — Employer did not deposit the employee's SSF contributions during employment.",
    ],
    matched_precedents: [
      {
        nkp_index: "NKP 2079 - Decision No. 9812",
        judicial_doctrine: "Termination of employment without adhering to due process and notice windows constitutes a compensable breach.",
        actionable_recommendation: "Formulate a dispute claim targeting back-wages and structural severance remedies.",
      },
      {
        nkp_index: "NKP 2078 - Decision No. 9634",
        judicial_doctrine: "An employer who withholds salary beyond the 15th of the following month is in breach of the Labor Act 2074 and is liable for compound interest on unpaid wages at the statutory rate.",
        actionable_recommendation: "File a wage recovery claim at the Department of Labor within 90 days, citing this precedent to demand principal plus statutory interest.",
      },
      {
        nkp_index: "NKP 2077 - Decision No. 9487",
        judicial_doctrine: "Failure to deposit Social Security Fund contributions constitutes a criminal offense under Section 18 of the Social Security Act 2074 and can result in employer penalties up to NPR 50,000.",
        actionable_recommendation: "File a parallel complaint with the Social Security Fund Board to recover missed contributions and trigger an employer audit.",
      },
    ],
  },
  pleading: {
    target_authority: "श्रम कार्यालय, काठमाडौँ जिल्ला",
    subject_heading: "विषय: अनधिकृत बर्खास्तगी तथा बाँकी पारिश्रमिक भुक्तानीको माग सम्बन्धमा",
    prayer_body:
      "सेवामा,\n\nश्रीमान् कार्यालय प्रमुख ज्यू,\n\nसादर निवेदन गर्दछु कि म TechSoft Pvt. Ltd. मा मिति २०७८/०३/१५ देखि कार्यरत थिएँ। मेरो मासिक तलब रू. ६५,०००/- तोकिएको थियो।\n\n१. कम्पनीले मिति २०८०/११/१५ (फाल्गुन १५, २०८०) मा मलाई कुनै लिखित सूचना वा कारण नदिई सेवाबाट हटाइयो — श्रम ऐन, २०७४ को दफा २५(१) को उल्लंघन।\n\n२. कम्पनीले पछिल्लो २ महिनाको तलब (जम्मा रू. १,३०,०००/-) भुक्तानी गरेको छैन — दफा ४१ को उल्लंघन।\n\n३. रोजगारदाताले भविष्यनिधि योगदान फिर्ता गर्न अस्वीकार गरेको छ — समाजिक सुरक्षा ऐन, २०७४ को दफा १८ को उल्लंघन।\n\n४. निर्देशक श्री विक्रम अधिकारीले मेरो नियुक्ति पत्र र तलब स्लिप बमोजिमका कानूनी दायित्वहरू पूरा नगरी मुलुकी देवानी संहिता, २०७४ को दफा ५६ बमोजिम सम्झौताको उल्लंघन गरेका छन्।\n\nअतः उपरोक्त व्यहोरा अनुसार कानूनी व्यवस्था बमोजिम न्याय पाऊँ भनी यो निवेदन गर्दछु।",
    remedy_demanded:
      "१. श्रम ऐन, २०७४ को दफा २५(१) बमोजिम ३० दिनको सूचना अवधिको क्षतिपूर्ति रू. ६५,०००/- भुक्तानी गराइनु पर्ने।\n२. बाँकी २ महिनाको पारिश्रमिक रू. १,३०,०००/- ब्याज सहित भुक्तानी गराइनु पर्ने।\n३. अनधिकृत बर्खास्तगीको क्षतिपूर्ति वा पुनर्बहाली गराइनु पर्ने।\n४. भविष्यनिधि योगदान सम्पूर्ण रकम फिर्ता गराइनु पर्ने।",
    signatory_placeholder: "निवेदक: __________________\nदस्तखत: __________________\nमिति: __________________\nसम्पर्क: __________________",
  },
};

const RESOURCES = [
  { label: "Official Law Database", title: "Nepal Law Commission", desc: "The official statutory database of Nepal — verified source for all Acts, Rules, and the Constitution.", url: "https://lawcommission.gov.np/" },
  { label: "Reporting Platform", title: "Cyber Bureau Nepal Police", desc: "Official platform to report cybercrime, online fraud, and digital harassment.", url: "https://cyberbureau.nepalpolice.gov.np/" },
  { label: "Civil Law", title: "Family & Marriage Law", desc: "Muluki Civil Code on marriage, divorce, inheritance, and child custody under Nepali law." },
  { label: "Labor Law", title: "Labor & Employment", desc: "Labor Act 2074, worker rights, termination rules, social security, and dispute resolution." },
  { label: "Procedure", title: "Court System & Procedures", desc: "How to file cases, appeal processes, Supreme Court to District Court hierarchy in Nepal." },
  { label: "Business Law", title: "Company & Business Law", desc: "Company Act 2063, business registration, foreign investment, and commercial regulations." },
];

const SUGGESTIONS = [
  "What are my fundamental rights under Nepal's constitution?",
  "How do I register land or property in Nepal?",
  "What is the divorce process under Nepali law?",
  "How can I file a complaint in District Court?",
  "What are my rights as an employee in Nepal?",
  "How do I register a company in Nepal?",
];

// ─── UI TRANSLATIONS ──────────────────────────────────────────────────────────

interface UiText {
  logoSubtitle: string; newChat: string; documentAnalyzer: string; recent: string;
  myAccount: string; logOut: string; home: string; applicationDraft: string;
  badge: string; heroTitle: string; heroTitleLine2: string; heroSubtitle: string;
  inputPlaceholder: string; askButton: string; resourcesHeading: string; disclaimer: string;
  chatEmptyTitle: string; chatEmptySubtitle: string;
  chatPlaceholder: string; docPlaceholder: string; footerDisclaimer: string;
  dropZoneTitle: string; dropZoneSubtitle: string; dropZoneHint: string;
  uploadDocument: string;
  suggestions: string[]; resources: typeof RESOURCES;
}

const UI_TEXT: Record<"en" | "ne", UiText> = {
  en: {
    logoSubtitle: "Nepal Legal Assistant",
    newChat: "New Chat", documentAnalyzer: "Document Analyzer",
    recent: "Recent", myAccount: "My Account", logOut: "Log Out",
    home: "Home", applicationDraft: "Application Draft",
    badge: "Nepal Legal AI · RAG-powered",
    heroTitle: "Your legal questions,", heroTitleLine2: "answered in Nepali law.",
    heroSubtitle: "Ask about Nepal's constitution, civil code, labor rights, property law — grounded in verified legal sources.",
    inputPlaceholder: "Ask a legal question about Nepal...", askButton: "Ask",
    resourcesHeading: "Legal Resources",
    disclaimer: "Nyaya AI provides general legal information based on Nepali law and does not constitute formal legal advice. For matters requiring legal representation, consult a registered advocate (अधिवक्ता) with the Nepal Bar Association.",
    chatEmptyTitle: "Ask a legal question", chatEmptySubtitle: "Grounded in Nepal's constitution and laws",
    chatPlaceholder: "Describe your legal issue or ask about Nepal law...",
    docPlaceholder: "Ask a question about the document...",
    footerDisclaimer: "Nyaya AI may make mistakes. Verify important matters with a registered advocate.",
    dropZoneTitle: "Upload a document to analyze",
    dropZoneSubtitle: "Drag and drop, or click to browse",
    dropZoneHint: "Legal contracts, agreements, notices, reports",
    uploadDocument: "Upload document",
    suggestions: SUGGESTIONS,
    resources: RESOURCES,
  },
  ne: {
    logoSubtitle: "नेपाल कानूनी सहायक",
    newChat: "नयाँ कुराकानी", documentAnalyzer: "कागजात विश्लेषक",
    recent: "हालका", myAccount: "मेरो खाता", logOut: "बाहिर निक्लनु",
    home: "गृहपृष्ठ", applicationDraft: "आवेदन मस्यौदा",
    badge: "नेपाल कानूनी AI · RAG-संचालित",
    heroTitle: "तपाईंका कानूनी प्रश्नहरू,", heroTitleLine2: "नेपाली कानूनमा उत्तर।",
    heroSubtitle: "नेपालको संविधान, नागरिक संहिता, श्रम अधिकार, सम्पत्ति कानूनबारे सोध्नुहोस् — प्रमाणित कानूनी स्रोतमा आधारित।",
    inputPlaceholder: "नेपालको कानूनी प्रश्न सोध्नुहोस्...", askButton: "सोध्नुहोस्",
    resourcesHeading: "कानूनी स्रोतहरू",
    disclaimer: "Nyaya AI ले नेपाली कानूनमा आधारित सामान्य कानूनी जानकारी प्रदान गर्दछ र यो औपचारिक कानूनी परामर्श होइन। कानूनी प्रतिनिधित्व आवश्यक पर्ने विषयमा नेपाल बार एसोसिएसनमा दर्ता अधिवक्तासँग परामर्श गर्नुहोस्।",
    chatEmptyTitle: "कानूनी प्रश्न सोध्नुहोस्", chatEmptySubtitle: "नेपालको संविधान र कानूनमा आधारित",
    chatPlaceholder: "आफ्नो कानूनी समस्या वर्णन गर्नुहोस् वा नेपाली कानूनबारे सोध्नुहोस्...",
    docPlaceholder: "कागजातबारे प्रश्न सोध्नुहोस्...",
    footerDisclaimer: "Nyaya AI ले गल्ती गर्न सक्छ। महत्त्वपूर्ण विषयमा दर्ता अधिवक्तासँग परामर्श गर्नुहोस्।",
    dropZoneTitle: "विश्लेषण गर्न कागजात अपलोड गर्नुहोस्",
    dropZoneSubtitle: "तान्नुस् र छोड्नुस् वा ब्राउज गर्न क्लिक गर्नुस्",
    dropZoneHint: "कानूनी सम्झौता, करार, सूचना, प्रतिवेदन",
    uploadDocument: "कागजात अपलोड गर्नुहोस्",
    suggestions: [
      "नेपालको संविधानअन्तर्गत मेरा मौलिक अधिकारहरू के हुन्?",
      "नेपालमा जग्गा वा सम्पत्ति दर्ता कसरी गर्ने?",
      "नेपाली कानूनअन्तर्गत सम्बन्धविच्छेद प्रक्रिया के हो?",
      "जिल्ला अदालतमा उजुरी कसरी दर्ता गर्ने?",
      "नेपालमा कर्मचारीको रूपमा मेरा अधिकारहरू के हुन्?",
      "नेपालमा कम्पनी दर्ता कसरी गर्ने?",
    ],
    resources: [
      { label: "आधिकारिक कानून डेटाबेस", title: "नेपाल कानून आयोग", desc: "नेपालको आधिकारिक वैधानिक डेटाबेस — सबै ऐन, नियम र संविधानको प्रमाणित स्रोत।", url: "https://lawcommission.gov.np/" },
      { label: "रिपोर्टिङ प्लेटफर्म", title: "साइबर ब्यूरो नेपाल प्रहरी", desc: "साइबरक्राइम, अनलाइन ठगी र डिजिटल उत्पीडन रिपोर्ट गर्ने आधिकारिक प्लेटफर्म।", url: "https://cyberbureau.nepalpolice.gov.np/" },
      { label: "नागरिक कानून", title: "पारिवारिक तथा विवाह कानून", desc: "नेपाली कानूनअन्तर्गत मुलुकी देवानी संहितामा विवाह, सम्बन्धविच्छेद, सम्पत्ति र बाल अभिरक्षा।" },
      { label: "श्रम कानून", title: "श्रम तथा रोजगार", desc: "श्रम ऐन २०७४, कामदारका अधिकार, बर्खास्तीका नियम, सामाजिक सुरक्षा र विवाद समाधान।" },
      { label: "प्रक्रिया", title: "अदालत प्रणाली तथा कार्यविधि", desc: "नेपालमा मुद्दा दर्ता, पुनरावेदन प्रक्रिया, सर्वोच्च अदालतदेखि जिल्ला अदालतसम्मको पदानुक्रम।" },
      { label: "व्यापार कानून", title: "कम्पनी तथा व्यापार कानून", desc: "कम्पनी ऐन २०६३, व्यवसाय दर्ता, विदेशी लगानी र व्यावसायिक नियमहरू।" },
    ],
  },
};

// ─── HELPERS ──────────────────────────────────────────────────────────────────

function recoverNepali(text: string): string {
  if (!text || (!text.includes("à¤") && !text.includes("à¥"))) return text;
  try {
    return new TextDecoder("utf-8").decode(new Uint8Array([...text].map((c) => c.charCodeAt(0) & 0xff)));
  } catch { return text; }
}

function renderMarkdown(text: string, t: Theme): React.ReactNode {
  const renderInline = (str: string, key: number) => {
    const parts = str.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g);
    return (
      <span key={key}>
        {parts.map((p, i) => {
          if (p.startsWith("**") && p.endsWith("**")) {
            return <strong key={i} style={{ fontWeight: 600, color: t.text }}>{p.slice(2, -2)}</strong>;
          }
          if (p.startsWith("*") && p.endsWith("*")) {
            return <em key={i} style={{ fontStyle: "italic", color: t.text2 }}>{p.slice(1, -1)}</em>;
          }
          return p;
        })}
      </span>
    );
  };
  const lines = text.split("\n");
  return (
    <>
      {lines.map((line, i) => {
        if (line.startsWith("## ")) {
          return <div key={i} style={{ fontSize: 18, fontWeight: 700, color: t.text, marginTop: i > 0 ? 16 : 0, marginBottom: 8 }}>{renderInline(line.slice(3), i)}</div>;
        }
        if (line.startsWith("### ")) {
          return <div key={i} style={{ fontSize: 14, fontWeight: 700, color: t.text, marginTop: i > 0 ? 14 : 0, marginBottom: 6, textTransform: "uppercase", letterSpacing: 0.5 }}>{renderInline(line.slice(4), i)}</div>;
        }
        if (line.startsWith("• ") || line.startsWith("- ") || line.startsWith("* ")) {
          return (
            <div key={i} style={{ display: "flex", gap: 10, marginTop: i > 0 ? 5 : 0, alignItems: "flex-start" }}>
              <span style={{ color: t.accent, fontWeight: 700, flexShrink: 0, marginTop: 2, fontSize: 14, lineHeight: 1 }}>•</span>
              <span style={{ lineHeight: 1.7 }}>{renderInline(line.slice(2), i)}</span>
            </div>
          );
        }
        if (line === "") return <div key={i} style={{ height: 10 }} />;
        return <div key={i} style={{ lineHeight: 1.7 }}>{renderInline(line, i)}</div>;
      })}
    </>
  );
}

// ─── ICONS ────────────────────────────────────────────────────────────────────

const Icon = {
  Send: () => (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
      <path d="M8 13V3M8 3L3.5 7.5M8 3L12.5 7.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  ),
  SidebarToggle: () => (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="3" width="18" height="18" rx="2"/><line x1="9" y1="3" x2="9" y2="21"/>
    </svg>
  ),
  PanelRight: () => (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="3" width="18" height="18" rx="2"/><line x1="15" y1="3" x2="15" y2="21"/>
    </svg>
  ),
  Close: () => (
    <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
      <path d="M2 2l10 10M12 2L2 12" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
    </svg>
  ),
  Plus: () => (
    <svg width="13" height="13" viewBox="0 0 13 13" fill="none">
      <path d="M6.5 1v11M1 6.5h11" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round"/>
    </svg>
  ),
  Book: () => (
    <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
      <path d="M2 1.5h8a1 1 0 011 1v10a1 1 0 01-1 1H2a1 1 0 01-1-1v-10a1 1 0 011-1zM7 1.5v12" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round"/>
    </svg>
  ),
  Arrow: () => (
    <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
      <path d="M2.5 6h7M6.5 3l3 3-3 3" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  ),
  User: () => (
    <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
      <circle cx="7" cy="4.5" r="2.5" stroke="currentColor" strokeWidth="1.3"/>
      <path d="M2 12c0-2.761 2.239-4 5-4s5 1.239 5 4" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round"/>
    </svg>
  ),
  Back: () => (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
      <path d="M10 3L5 8l5 5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  ),
  Chat: () => (
    <svg width="13" height="13" viewBox="0 0 13 13" fill="none">
      <path d="M1.5 2A1 1 0 012.5 1h8a1 1 0 011 1v6a1 1 0 01-1 1H5L2 11.5V9H2.5a1 1 0 01-1-1V2z" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  ),
  Upload: () => (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/>
      <polyline points="17 8 12 3 7 8"/>
      <line x1="12" y1="3" x2="12" y2="15"/>
    </svg>
  ),
  Scale: () => (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6"/>
    </svg>
  ),
  ExternalLink: () => (
    <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M18 13v6a2 2 0 01-2 2H5a2 2 0 01-2-2V8a2 2 0 012-2h6"/>
      <polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>
    </svg>
  ),
  ChevronDown: () => (
    <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
      <path d="M3 5l4 4 4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  ),
  ChevronUp: () => (
    <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
      <path d="M3 9l4-4 4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  ),
  FileText: () => (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/>
      <polyline points="14 2 14 8 20 8"/>
      <line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>
    </svg>
  ),
  Paperclip: () => (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21.44 11.05l-9.19 9.19a6 6 0 01-8.49-8.49l9.19-9.19a4 4 0 015.66 5.66l-9.2 9.19a2 2 0 01-2.83-2.83l8.49-8.48"/>
    </svg>
  ),
  FileDoc: () => (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/>
      <line x1="9" y1="13" x2="15" y2="13"/><line x1="9" y1="17" x2="13" y2="17"/>
    </svg>
  ),
  Moon: () => (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
    </svg>
  ),
  Sun: () => (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="5"/>
      <line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/>
      <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/>
      <line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/>
      <line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
    </svg>
  ),
};

// ─── SMALL COMPONENTS ─────────────────────────────────────────────────────────

function TypingDots({ t }: { t: Theme }) {
  return (
    <div style={{ display: "flex", gap: 5, alignItems: "center", padding: "6px 0" }}>
      {[0, 1, 2].map((i) => (
        <div key={i} style={{ width: 6, height: 6, borderRadius: "50%", background: t.text3, animation: `dot-bounce 1.3s ease-in-out ${i * 0.18}s infinite` }} />
      ))}
    </div>
  );
}

function Collapsible({ title, icon, children, defaultOpen = false, t }: any) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div style={{ background: t.surfaceCard, backdropFilter: "blur(16px)", WebkitBackdropFilter: "blur(16px)", border: `1px solid ${t.border}`, borderRadius: 10, overflow: "hidden" }}>
      <button
        onClick={() => setOpen((v: boolean) => !v)}
        style={{ width: "100%", display: "flex", alignItems: "center", gap: 8, padding: "11px 14px", background: "none", border: "none", cursor: "pointer", fontFamily: FONT, textAlign: "left" }}
      >
        <span style={{ color: t.accent, display: "flex" }}>{icon}</span>
        <span style={{ flex: 1, fontSize: 13, fontWeight: 600, color: t.text }}>{title}</span>
        <span style={{ color: t.text3 }}>{open ? <Icon.ChevronUp /> : <Icon.ChevronDown />}</span>
      </button>
      {open && (
        <div style={{ padding: "0 14px 12px", borderTop: `1px solid ${t.borderSubtle}` }}>
          {children}
        </div>
      )}
    </div>
  );
}

// ─── INCIDENT CARD ────────────────────────────────────────────────────────────

function IncidentCard({ incident, pleading, onViewDraft, t }: { incident: any; pleading?: any; onViewDraft?: () => void; t: Theme }) {
  const urgencyColor = incident?.urgency === "CRITICAL" ? t.red : incident?.urgency === "URGENT" ? t.warn : t.green;
  const urgencyLabel = incident?.urgency === "CRITICAL" ? "Critical — act immediately" : incident?.urgency === "URGENT" ? "Urgent — file soon" : "Within time limit";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 12 }}>
      {/* Urgency — minimal dot + text, no pill */}
      {incident?.urgency && (
        <div style={{ display: "flex", alignItems: "center", gap: 7, fontSize: 12.5, color: t.text3, fontFamily: FONT }}>
          <span style={{ width: 7, height: 7, borderRadius: "50%", background: urgencyColor, flexShrink: 0, display: "inline-block" }} />
          {urgencyLabel} · {incident.remaining_hadh_myad_days} days to file (Hadh-Myad)
        </div>
      )}

      {/* Laws breached */}
      {incident?.breached_rights?.length > 0 && (
        <Collapsible title={`Laws Breached under Muluki Code (${incident.breached_rights.length})`} icon={<Icon.Scale />} defaultOpen={true} t={t}>
          <div style={{ paddingTop: 10, display: "flex", flexDirection: "column", gap: 7 }}>
            {incident.breached_rights.map((right: string, i: number) => (
              <div key={i} style={{ display: "flex", gap: 10, alignItems: "flex-start", padding: "8px 10px", background: t.accentSoft, borderRadius: 8, border: `1px solid ${t.accentBorder}` }}>
                <span style={{ minWidth: 20, height: 20, borderRadius: "50%", background: t.accentSoft, color: t.accent, fontSize: 11, fontWeight: 600, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0, border: `1px solid ${t.accentBorder}`, fontFamily: FONT }}>
                  {i + 1}
                </span>
                <span style={{ fontSize: 13, color: t.text2, lineHeight: 1.6, fontFamily: FONT }}>{right}</span>
              </div>
            ))}
          </div>
        </Collapsible>
      )}

      {/* Similar cases */}
      {incident?.matched_precedents?.length > 0 && (
        <Collapsible title={`Similar Cases — Nepal Kanoon Patrika (${incident.matched_precedents.length})`} icon={<Icon.Book />} defaultOpen={true} t={t}>
          <div style={{ paddingTop: 10, display: "flex", flexDirection: "column", gap: 10 }}>
            {incident.matched_precedents.map((p: any, i: number) => (
              <div key={i} style={{ padding: "10px 12px", background: t.accentSoft, borderRadius: 10, border: `1px solid ${t.accentBorder}` }}>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 7, gap: 8 }}>
                  <span style={{ fontSize: 11.5, fontWeight: 600, color: t.accent, fontFamily: `${DEVA_FONT}, ${FONT}`, flex: 1 }}>
                    {recoverNepali(p.nkp_index || "")}
                  </span>
                  <a href="https://nkp.gov.np" target="_blank" rel="noopener noreferrer" style={{ display: "inline-flex", alignItems: "center", gap: 4, fontSize: 11, color: t.accent, textDecoration: "none", padding: "3px 8px", borderRadius: 6, background: t.accentSoft, fontFamily: FONT, fontWeight: 600, flexShrink: 0, border: `1px solid ${t.accentBorder}` }}>
                    NKP Source <Icon.ExternalLink />
                  </a>
                </div>
                <p style={{ fontSize: 12.5, color: t.text3, lineHeight: 1.6, margin: "0 0 5px", fontFamily: FONT }}>
                  <strong style={{ color: t.text2, fontWeight: 600 }}>Doctrine:</strong> {p.judicial_doctrine}
                </p>
                <p style={{ fontSize: 12.5, color: t.text3, lineHeight: 1.6, margin: 0, fontFamily: FONT }}>
                  <strong style={{ color: t.text2, fontWeight: 600 }}>Recommendation:</strong> {p.actionable_recommendation}
                </p>
              </div>
            ))}
          </div>
        </Collapsible>
      )}

      {/* View draft button */}
      {pleading && onViewDraft && (
        <button
          onClick={onViewDraft}
          style={{ alignSelf: "flex-start", display: "flex", alignItems: "center", gap: 7, padding: "8px 15px", background: t.accentSoft, border: `1px solid ${t.accentBorder}`, borderRadius: 8, color: t.accent, fontSize: 13, fontWeight: 500, cursor: "pointer", fontFamily: FONT, transition: "all 0.15s" }}
          onMouseEnter={(e) => { e.currentTarget.style.background = t.dark ? "rgba(123,121,247,0.2)" : "rgba(88,86,214,0.14)"; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = t.accentSoft; }}
        >
          <Icon.FileText />
          View Legal Application Draft
          <Icon.Arrow />
        </button>
      )}
    </div>
  );
}

// ─── CHAT MESSAGE ─────────────────────────────────────────────────────────────

function ChatMessage({ msg, t, onOpenDraft }: { msg: any; t: Theme; onOpenDraft?: (inc: any, pl: any) => void }) {
  const isUser = msg.role === "user";
  return (
    <div style={{ display: "flex", justifyContent: isUser ? "flex-end" : "flex-start", padding: "8px 0", animation: "msg-in 0.2s ease" }}>
      <div style={{ maxWidth: "82%", display: "flex", flexDirection: "column" }}>
        <div style={{
          padding: isUser ? "10px 15px" : "10px 0",
          borderRadius: 14,
          background: isUser ? t.surfaceMsg : "transparent",
          backdropFilter: isUser ? "blur(12px)" : "none",
          WebkitBackdropFilter: isUser ? "blur(12px)" : "none",
          border: isUser ? `1px solid ${t.border}` : "none",
          boxShadow: isUser ? (t.dark ? "0 2px 12px rgba(0,0,0,0.25)" : "0 2px 10px rgba(0,0,0,0.05)") : "none",
          fontSize: 15,
          lineHeight: 1.7,
          fontFamily: FONT,
          color: t.text,
          fontWeight: 400,
        }}>
          {msg.typing ? <TypingDots t={t} /> : isUser ? msg.content : renderMarkdown(msg.content || "", t)}
        </div>
        {!msg.typing && (msg.incidentData || msg.pleadingData) && (
          <IncidentCard
            incident={msg.incidentData}
            pleading={msg.pleadingData}
            t={t}
            onViewDraft={onOpenDraft && msg.pleadingData ? () => onOpenDraft(msg.incidentData, msg.pleadingData) : undefined}
          />
        )}
      </div>
    </div>
  );
}

// ─── DOC ANALYZER DROP ZONE ───────────────────────────────────────────────────

function DocAnalyzerDropZone({ onUpload, onFileDrop, t, ui }: { onUpload: () => void; onFileDrop: (f: File) => void; t: Theme; ui: UiText }) {
  const [drag, setDrag] = useState(false);
  return (
    <div style={{ padding: "60px 0 40px", display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div
        onClick={onUpload}
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files[0]; if (f) onFileDrop(f); }}
        style={{ width: "100%", maxWidth: 480, border: `2px dashed ${drag ? t.accent : t.accentBorder}`, borderRadius: 16, padding: "48px 32px", textAlign: "center", cursor: "pointer", background: drag ? t.accentSoft : t.surfaceCard, transition: "all 0.18s" }}
      >
        <div style={{ width: 52, height: 52, borderRadius: 14, background: t.accentSoft, border: `1px solid ${t.accentBorder}`, display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 16px", color: t.accent }}>
          <Icon.Upload />
        </div>
        <div style={{ fontSize: 17, fontWeight: 600, color: t.text, marginBottom: 8, fontFamily: FONT }}>{ui.dropZoneTitle}</div>
        <div style={{ fontSize: 13.5, color: t.text3, fontFamily: FONT, lineHeight: 1.6 }}>
          {ui.dropZoneSubtitle}<br />{ui.dropZoneHint}
        </div>
        <div style={{ marginTop: 20, display: "flex", gap: 6, justifyContent: "center", flexWrap: "wrap" }}>
          {["PDF", "DOCX", "XLSX", "PPTX", "Images"].map((fmt) => (
            <span key={fmt} style={{ padding: "3px 10px", borderRadius: 20, background: t.accentSoft, border: `1px solid ${t.accentBorder}`, color: t.accent, fontSize: 11.5, fontWeight: 500, fontFamily: FONT }}>{fmt}</span>
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── DOCUMENT UPLOAD HERO ─────────────────────────────────────────────────────

function DocumentUploadHero({ onUpload, t }: { onUpload: () => void; t: Theme }) {
  const [dragging, setDragging] = useState(false);
  return (
    <div
      onClick={onUpload}
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => { e.preventDefault(); setDragging(false); onUpload(); }}
      style={{ background: dragging ? t.accentSoft : t.surfaceCard, backdropFilter: "blur(20px)", WebkitBackdropFilter: "blur(20px)", border: `2px dashed ${dragging ? t.accent : t.accentBorder}`, borderRadius: 14, padding: "26px 24px", cursor: "pointer", textAlign: "center", transition: "all 0.18s", boxShadow: t.dark ? "0 4px 20px rgba(0,0,0,0.2)" : "0 4px 20px rgba(88,86,214,0.06)" }}
    >
      <div style={{ width: 44, height: 44, background: t.accentSoft, borderRadius: 12, display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 12px", color: t.accent, border: `1px solid ${t.accentBorder}` }}>
        <Icon.Upload />
      </div>
      <div style={{ fontSize: 14.5, fontWeight: 600, color: t.text, marginBottom: 4, fontFamily: FONT }}>Analyze Legal Document</div>
      <div style={{ fontSize: 13, color: t.text3, fontFamily: FONT, lineHeight: 1.55 }}>
        Upload a contract, agreement, or legal notice.<br/>We'll classify it and flag compliance issues automatically.
      </div>
      <div style={{ marginTop: 12, display: "inline-flex", alignItems: "center", gap: 5, padding: "5px 12px", borderRadius: 20, background: t.accentSoft, color: t.accent, fontSize: 11.5, fontWeight: 500, letterSpacing: 0.2, fontFamily: FONT, border: `1px solid ${t.accentBorder}` }}>
        PDF · DOCX · Images
      </div>
    </div>
  );
}

// ─── HOME PAGE ────────────────────────────────────────────────────────────────

function HomePage({ onStart, onSuggestion, onFileUpload, t, ui }: { onStart: () => void; onSuggestion: (s: string) => void; onFileUpload: () => void; t: Theme; ui: UiText }) {
  return (
    <div style={{ maxWidth: 840, margin: "0 auto", padding: "0 32px 80px" }}>
      <div style={{ textAlign: "center", padding: "60px 0 40px" }}>
        <div style={{ display: "inline-flex", alignItems: "center", gap: 6, background: t.surfaceCard, backdropFilter: "blur(12px)", WebkitBackdropFilter: "blur(12px)", color: t.text3, fontSize: 11, fontWeight: 600, padding: "5px 14px", borderRadius: 20, marginBottom: 20, letterSpacing: 0.8, textTransform: "uppercase", fontFamily: FONT, border: `1px solid ${t.border}` }}>
          {ui.badge}
        </div>
        <div style={{ fontSize: 42, fontWeight: 700, letterSpacing: -1, lineHeight: 1.1, fontFamily: FONT, color: t.text }}>
          {ui.heroTitle}<div>{ui.heroTitleLine2}</div>
        </div>
        <p style={{ fontSize: 17, color: t.text3, maxWidth: 460, margin: "20px auto 34px", lineHeight: 1.65, fontFamily: FONT, fontWeight: 400 }}>
          {ui.heroSubtitle}
        </p>

        <div onClick={onStart} style={{ display: "flex", alignItems: "center", gap: 12, background: t.surfaceMsg, backdropFilter: "blur(20px)", WebkitBackdropFilter: "blur(20px)", border: `1px solid ${t.border}`, borderRadius: 14, padding: "13px 16px", boxShadow: t.dark ? "0 4px 20px rgba(0,0,0,0.3)" : "0 4px 20px rgba(0,0,0,0.06)", cursor: "text", maxWidth: 560, margin: "0 auto", transition: "box-shadow 0.2s" }}
          onMouseEnter={(e) => { e.currentTarget.style.boxShadow = t.dark ? "0 8px 30px rgba(0,0,0,0.4)" : "0 8px 28px rgba(0,0,0,0.10)"; }}
          onMouseLeave={(e) => { e.currentTarget.style.boxShadow = t.dark ? "0 4px 20px rgba(0,0,0,0.3)" : "0 4px 20px rgba(0,0,0,0.06)"; }}
        >
          <span style={{ color: t.text3, display: "flex" }}><Icon.Book /></span>
          <span style={{ flex: 1, fontSize: 15, color: t.text3, fontFamily: FONT, textAlign: "left" }}>{ui.inputPlaceholder}</span>
          <div style={{ background: t.accent, color: "#fff", borderRadius: 8, padding: "6px 14px", fontSize: 13, fontWeight: 500, fontFamily: FONT, display: "flex", alignItems: "center", gap: 5 }}>
            {ui.askButton} <Icon.Arrow />
          </div>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 7, justifyContent: "center", maxWidth: 600, margin: "14px auto 0" }}>
          {ui.suggestions.slice(0, 4).map((s, i) => (
            <button key={i} onClick={() => onSuggestion(s)} style={{ background: t.surfaceCard, backdropFilter: "blur(8px)", WebkitBackdropFilter: "blur(8px)", border: `1px solid ${t.border}`, borderRadius: 20, padding: "6px 14px", fontSize: 12.5, color: t.text3, cursor: "pointer", fontFamily: FONT, transition: "all 0.15s" }}
              onMouseEnter={(e) => { e.currentTarget.style.color = t.text; e.currentTarget.style.background = t.surfaceMsg; }}
              onMouseLeave={(e) => { e.currentTarget.style.color = t.text3; e.currentTarget.style.background = t.surfaceCard; }}
            >{s}</button>
          ))}
        </div>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 20 }}>
        <div style={{ flex: 1, height: 1, background: t.borderSubtle }} />
        <span style={{ fontSize: 11, fontWeight: 600, color: t.text3, letterSpacing: 1, textTransform: "uppercase", fontFamily: FONT, whiteSpace: "nowrap" }}>{ui.resourcesHeading}</span>
        <div style={{ flex: 1, height: 1, background: t.borderSubtle }} />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))", gap: 10 }}>
        {ui.resources.map((r, i) => (
          <div key={i} onClick={() => r.url ? window.open(r.url, "_blank") : onSuggestion(`Tell me about ${r.title}`)}
            style={{ background: t.surfaceCard, backdropFilter: "blur(16px)", WebkitBackdropFilter: "blur(16px)", border: `1px solid ${t.border}`, borderRadius: 12, padding: "18px 16px", cursor: "pointer", transition: "all 0.15s", boxShadow: t.dark ? "none" : "0 2px 10px rgba(0,0,0,0.03)" }}
            onMouseEnter={(e) => { e.currentTarget.style.background = t.surfaceMsg; e.currentTarget.style.borderColor = t.accentBorder; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = t.surfaceCard; e.currentTarget.style.borderColor = t.border; }}
          >
            <div style={{ fontSize: 10, fontWeight: 600, color: t.text3, letterSpacing: 0.8, textTransform: "uppercase", fontFamily: FONT, marginBottom: 5 }}>{r.label}</div>
            <div style={{ fontSize: 14, fontWeight: 600, color: t.text, marginBottom: 6, fontFamily: FONT, display: "flex", alignItems: "center", gap: 6 }}>
              {r.title}{r.url && <span style={{ opacity: 0.4, display: "flex" }}><Icon.ExternalLink /></span>}
            </div>
            <div style={{ fontSize: 12.5, color: t.text3, lineHeight: 1.55, fontFamily: FONT }}>{r.desc}</div>
          </div>
        ))}
      </div>

      <div style={{ marginTop: 24, background: t.disclaimerBg, backdropFilter: "blur(12px)", WebkitBackdropFilter: "blur(12px)", border: `1px solid ${t.disclaimerBorder}`, borderRadius: 10, padding: "12px 16px", display: "flex", gap: 12, alignItems: "flex-start" }}>
        <span style={{ color: t.warn, fontSize: 15, flexShrink: 0, marginTop: 1 }}>⚠</span>
        <p style={{ fontSize: 12.5, color: t.disclaimerText, margin: 0, lineHeight: 1.6, fontFamily: FONT }}>
          <strong>Legal Disclaimer:</strong> {ui.disclaimer}
        </p>
      </div>
    </div>
  );
}

// ─── AUTH PAGE ────────────────────────────────────────────────────────────────

function AuthPage({ onLogin }: { onLogin: (t: string) => void }) {
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const initGoogle = () => {
      const google = (window as any).google;
      if (!google) return;
      google.accounts.id.initialize({
        client_id: "548937682942-slmp8h3kq7vupa1ctessr2bu3fp2hitq.apps.googleusercontent.com",
        callback: async (response: any) => {
          setLoading(true); setError("");
          try {
            const res = await fetch("http://localhost:8000/api/v1/auth/google", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id_token: response.credential }) });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Google authentication failed");
            onLogin(data.access_token);
          } catch (err: any) { setError(err.message); } finally { setLoading(false); }
        },
      });
      google.accounts.id.renderButton(document.getElementById("google-signin-btn"), { theme: "outline", size: "large", shape: "rectangular", width: 316 });
    };
    if (!document.getElementById("gsi-client")) {
      const script = document.createElement("script"); script.id = "gsi-client"; script.src = "https://accounts.google.com/gsi/client"; script.async = true; script.onload = initGoogle; document.body.appendChild(script);
    } else { initGoogle(); }
  }, [onLogin]);

  return (
    <div style={{ display: "flex", height: "100vh", alignItems: "center", justifyContent: "center", background: "linear-gradient(135deg, #f0f4ff 0%, #fdf0ff 50%, #f5f7fa 100%)", fontFamily: FONT }}>
      <div style={{ width: 380, background: "rgba(255,255,255,0.72)", backdropFilter: "blur(40px) saturate(180%)", WebkitBackdropFilter: "blur(40px) saturate(180%)", padding: 32, borderRadius: 20, border: "1px solid rgba(255,255,255,0.85)", boxShadow: "0 16px 48px rgba(0,0,0,0.1)" }}>
        <h2 style={{ textAlign: "center", margin: "0 0 8px", fontSize: 22, fontFamily: FONT, fontWeight: 700, color: "#1A1A2E" }}>Welcome to Nyaya AI</h2>
        <p style={{ textAlign: "center", color: "#7A7A98", margin: "0 0 24px", fontSize: 14, fontFamily: FONT }}>Sign in to your account</p>
        {error && <div style={{ background: "rgba(255,243,220,0.7)", color: "#7A5300", padding: 12, borderRadius: 8, fontSize: 13, marginBottom: 16 }}>{error}</div>}
        <div style={{ display: "flex", justifyContent: "center", opacity: loading ? 0.5 : 1, pointerEvents: loading ? "none" : "auto" }}>
          <div id="google-signin-btn" />
        </div>
        {loading && <div style={{ textAlign: "center", marginTop: 16, fontSize: 13, color: "#7A7A98", fontFamily: FONT }}>Authenticating...</div>}
      </div>
    </div>
  );
}

// ─── APP ──────────────────────────────────────────────────────────────────────

export default function App() {
  const [dark, setDark] = useState(() => localStorage.getItem("nyaya-dark") === "1");
  const [lang, setLang] = useState<"en" | "ne">(() => (localStorage.getItem("nyaya-lang") as "en" | "ne") || "en");
  const ui = UI_TEXT[lang];
  const toggleLang = () => setLang((l) => { const next = l === "en" ? "ne" : "en"; localStorage.setItem("nyaya-lang", next); return next; });
  const t = dark ? DARK : LIGHT;

  const [token, setToken] = useState(DEV_MODE ? "dev-token" : (localStorage.getItem("token") || ""));
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [view, setView] = useState("home");
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [draftPanelOpen, setDraftPanelOpen] = useState(false);
  const [activeDraft, setActiveDraft] = useState<{ incident: any; pleading: any } | null>(null);
  const [chatHistory, setChatHistory] = useState<any[]>([]);
  const [chatMode, setChatMode] = useState<"chat" | "doc-analyzer">("chat");
  const [docContext, setDocContext] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const docInputRef = useRef<HTMLInputElement>(null);
  const msgIdRef = useRef(0);
  const nextMsgId = () => ++msgIdRef.current;

  const toggleDark = () => setDark((v) => { const n = !v; localStorage.setItem("nyaya-dark", n ? "1" : "0"); return n; });

  useEffect(() => {
    if (!document.getElementById("inter-font")) {
      const link = document.createElement("link");
      link.id = "inter-font";
      link.rel = "stylesheet";
      link.href = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Devanagari:wght@400;600;700&display=swap";
      document.head.appendChild(link);
    }
  }, []);

  const fetchSessions = async () => {
    if (!token) return;
    try {
      const res = await fetch("http://localhost:8000/api/v1/legal/chat/sessions", { headers: { Authorization: `Bearer ${token}` } });
      if (res.ok) setChatHistory(await res.json());
    } catch {}
  };

  useEffect(() => { fetchSessions(); }, [token]);

  const loadSession = async (id: string) => {
    if (!token) return;
    setLoading(true);
    try {
      const res = await fetch(`http://localhost:8000/api/v1/legal/chat/${id}/history`, { headers: { Authorization: `Bearer ${token}` } });
      if (res.ok) {
        const raw: any[] = await res.json();
        // Forward-look dedup: when two consecutive messages share the same content,
        // drop the first (which may have a wrong role) and keep the second (correct role).
        const deduped = raw.filter((m, i) => i === raw.length - 1 || m.content !== raw[i + 1].content);
        setMessages(deduped.map((m, i) => ({ role: m.role, content: m.content, id: i })));
        setSessionId(id); setView("chat"); setActiveDraft(null); setDraftPanelOpen(false); setChatMode("chat");
      }
    } catch {} finally { setLoading(false); }
  };

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  const handleFile = async (file: File) => {
    setView("chat");
    const userMessage = { role: "user", content: `Uploaded document: ${file.name}`, id: nextMsgId() };
    const typing = { role: "assistant", typing: true, id: nextMsgId() };
    setMessages((prev) => [...prev, userMessage, typing]); setLoading(true);
    try {
      const fd = new FormData(); fd.append("file", file);
      const res = await fetch("http://localhost:8000/api/v1/legal/analyze-document", { method: "POST", headers: { Authorization: `Bearer ${token}` }, body: fd });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        const detail: string = err.detail ?? "";
        if (res.status === 413 || detail.toLowerCase().includes("rate limit") || detail.toLowerCase().includes("too large")) {
          throw new Error("rate_limit");
        }
        throw new Error(detail || `HTTP ${res.status}`);
      }
      const d = await res.json();
      const cls = d.classification ?? {};
      const val = d.validity ?? {};
      const sum = d.summary ?? {};
      const kd = d.key_data ?? {};
      const aud = d.audit ?? {};
      const ps = d.plain_language ?? {};
      const flags: any[] = d.red_flags ?? [];
      const impacts: any[] = d.party_impacts ?? [];
      const remSteps: string[] = d.remediation?.steps ?? [];

      // Classify simply as Contract or Agreement
      const docKind = (cls.legal_characterization ?? "").toLowerCase().includes("non-binding") ? "Agreement" : "Contract";
      const rec = ps.overall_recommendation ?? "See legal counsel";

      const lines: string[] = [
        `## Document Analysis: ${file.name}`,
        "",
        `### 1. DOCUMENT CLASSIFICATION`,
        `**Family:** ${cls.document_family ?? "—"}`,
        `**Form:** ${cls.legal_form ?? "—"}`,
        `**Type:** ${cls.specific_document_type ?? cls.document_type ?? "Unknown"}`,
        `**Characterization:** ${cls.legal_characterization ?? "—"}`,
        cls.legal_justification ? `\n*Justification: ${cls.legal_justification}*` : "",
        "",
        `### 2. VALIDITY & ENFORCEABILITY`,
        `**Status:** ${val.enforceability_status ?? "—"}`,
        val.validity_reasoning ? `\n*Reasoning: ${val.validity_reasoning}*` : "",
        "",
        `### 3. DOCUMENT SUMMARY`,
        `**Parties:** ${(sum.primary_parties ?? []).join(", ") || "—"}`,
        `**Subject:** ${sum.core_subject_matter ?? "—"}`,
        sum.key_obligations ? `**Obligations:** ${sum.key_obligations}` : "",
        sum.financial_parameters ? `**Financial Terms:** ${sum.financial_parameters}` : "",
        sum.important_dates ? `**Key Dates:** ${sum.important_dates}` : "",
        sum.overall_legal_effect ? `\n*Legal Effect: ${sum.overall_legal_effect}*` : "",
        "",
        `### 4. DATA EXTRACTION`,
        `**Execution Date:** ${kd.execution_date && kd.execution_date !== "Not found in document" ? kd.execution_date : "—"}`,
        `**Signatures:** ${kd.signatures_present ? "Present" : "Missing"}  |  **Thumbprints:** ${kd.thumbprints_present ? "Present" : "Missing"}`,
        (kd.witnesses ?? []).length > 0 ? `**Witnesses:** ${kd.witnesses.join(", ")}` : "",
        (kd.guarantors ?? []).length > 0 ? `**Guarantors:** ${kd.guarantors.join(", ")}` : "",
        (kd.monetary_amounts ?? []).length > 0 ? `**Amounts:** ${kd.monetary_amounts.join(", ")}` : "",
        kd.property_details ? `**Property:** ${kd.property_details}` : "",
        "",
        `### 5. LEGAL REVIEW`,
        (aud.missing_execution_elements ?? []).length > 0 ? `**Missing Elements:** ${aud.missing_execution_elements.join(", ")}` : "**Missing Elements:** None",
        (aud.compliance_issues ?? []).length > 0 ? `**Issues:** ${aud.compliance_issues.join("; ")}` : "**Issues:** None flagged",
        "",
        `### 6. FINANCIAL REVIEW`,
        `**Compound Interest (ब्याजको ब्याज):** ${aud.has_compound_interest ? "Present" : "None"}`,
        `**Interest > 10% p.a.:** ${aud.interest_exceeds_threshold ? "Yes" : "No"}`,
        "",
      ];

      if (flags.length > 0) {
        lines.push(`### 7. WARNINGS`);
        for (const f of flags) {
          lines.push(`\n**[${f.severity}]** ${f.description}`);
          if (f.consequence) lines.push(`Consequence: ${f.consequence}`);
          if (f.corrective_action) lines.push(`Action required: ${f.corrective_action}`);
        }
        lines.push("");
      } else {
        lines.push(`### 7. WARNINGS\nNo critical warnings flagged.\n`);
      }

      lines.push(
        `### 8. RECOMMENDATIONS`,
        `**${rec}**`,
        ps.recommendation_reasoning ? `\n*Reasoning: ${ps.recommendation_reasoning}*` : "",
        aud.remedial_advice ? `\n**Advice:** ${aud.remedial_advice}` : ""
      );

      if (remSteps.length > 0) {
        lines.push("", `**Remediation Steps:**`);
        remSteps.forEach((s, i) => lines.push(`${i + 1}. ${s}`));
      }

      const reply = lines.filter((l) => l !== undefined && l !== "").join("\n");
      setDocContext(reply);
      const replyId = nextMsgId();
      setMessages((prev) => prev.map((m) => m.typing ? { role: "assistant", content: reply, id: replyId } : m));
    } catch (err: any) {
      const isRateLimit = err?.message === "rate_limit";
      const msg = isRateLimit
        ? "The analysis service is busy — please wait 60 seconds and try again. (The AI model has a per-minute request limit.)"
        : `Document analysis failed: ${err?.message || "Unknown error"}. Please try again.`;
      const errId = nextMsgId();
      setMessages((prev) => prev.map((m) => m.typing ? { role: "assistant", content: msg, id: errId } : m));
    } finally { setLoading(false); }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]; if (!file) return;
    e.target.value = "";
    handleFile(file);
  };

  const triggerFileUpload = () => fileInputRef.current?.click();

  const handleChatAttachment = async (file: File) => {
    const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
    const isReadable = file.type.startsWith("text/") || ["txt", "csv", "md", "json"].includes(ext);
    const isImage = file.type.startsWith("image/");

    let apiPayload: string;
    if (isReadable) {
      const text = await file.text().catch(() => "");
      apiPayload = `[FILE_CONTEXT][Attached file: ${file.name}]\n\n${text.slice(0, 8000)}\n\nPlease help me understand or work with the content above.`;
    } else if (isImage) {
      apiPayload = `[FILE_CONTEXT][Image attached: ${file.name}] The user has shared an image. Acknowledge it and let them know you can help interpret screenshots, photos of documents, or evidence if they describe what they need assistance with.`;
    } else {
      apiPayload = `[FILE_CONTEXT][File attached: ${file.name}] The user has shared this file as context for their question. Acknowledge the file and ask what specific help they need with it. Note: for structured legal document analysis (extraction, auditing, summarization), suggest using the Document Analyzer tool in the sidebar.`;
    }

    sendMessage(apiPayload, `📎 ${file.name}`);
  };

  const sendMessage = async (text?: string, displayText?: string) => {
    const userMsg = text || input.trim();
    if (!userMsg || loading) return;
    setInput(""); setView("chat");

    // In doc-analyzer mode, prepend document context so the chat backend understands the document.
    // The displayed text stays as the user's question only.
    const apiMsg = (chatMode === "doc-analyzer" && docContext && !sessionId)
      ? `[FILE_CONTEXT][Document Analysis Result]\n\n${docContext}\n\nUser question: ${userMsg}`
      : userMsg;

    const userMsgId = nextMsgId();
    const typingId = nextMsgId();
    const streamMsgId = nextMsgId();
    setMessages((prev) => [...prev, { role: "user", content: displayText || userMsg, id: userMsgId }, { role: "assistant", typing: true, id: typingId }]);
    setLoading(true);

    try {
      if (DEV_MODE) {
        await new Promise((r) => setTimeout(r, 900));
        const d = { ...MOCK_RESPONSE };
        setMessages((prev) => prev.map((m) => m.typing ? { role: "assistant", content: d.reply, id: streamMsgId, incidentData: d.incident, pleadingData: d.pleading } : m));
        if (d.incident && d.pleading) setActiveDraft({ incident: d.incident, pleading: d.pleading });
      } else {
        const wasNew = !sessionId;
        const res = await fetch("http://localhost:8000/api/v1/legal/chat/stream", { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }, body: JSON.stringify({ message: apiMsg, session_id: sessionId || null }) });
        if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "", content = "", firstToken = true;

        // eslint-disable-next-line no-constant-condition
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n"); buffer = lines.pop() ?? "";
          for (const line of lines) {
            if (!line.startsWith("data: ")) continue;
            const jsonStr = line.slice(6).trim(); if (!jsonStr) continue;
            try {
              const ev = JSON.parse(jsonStr);
              if (ev.type === "token") {
                if (firstToken) { firstToken = false; content = ev.content; setMessages((prev) => prev.map((m) => m.typing ? { role: "assistant", content, id: streamMsgId, streaming: true } : m)); }
                else { content += ev.content; setMessages((prev) => prev.map((m) => m.id === streamMsgId ? { ...m, content } : m)); }
              } else if (ev.type === "done") {
                if (ev.session_id) setSessionId(ev.session_id);
                setMessages((prev) => prev.map((m) => m.id === streamMsgId ? { ...m, streaming: false, incidentData: ev.incident ?? null, pleadingData: ev.pleading ?? null } : m));
                if (ev.incident && ev.pleading) setActiveDraft({ incident: ev.incident, pleading: ev.pleading });
                if (wasNew && ev.session_id) fetchSessions();
              } else if (ev.type === "error") {
                setMessages((prev) => prev.map((m) => (m.typing || m.id === streamMsgId) ? { role: "assistant", content: "Error: " + ev.detail, id: streamMsgId } : m));
              }
            } catch {}
          }
        }
      }
    } catch {
      setMessages((prev) => prev.map((m) => (m.typing || m.id === streamMsgId) ? { role: "assistant", content: "Sorry, I encountered an error connecting to the Nyaya backend. Ensure your FastAPI server is running on port 8000.", id: streamMsgId } : m));
    } finally { setLoading(false); setTimeout(() => inputRef.current?.focus(), 100); }
  };

  const newChat = () => { setMessages([]); setView("home"); setSessionId(null); setActiveDraft(null); setDraftPanelOpen(false); setChatMode("chat"); setDocContext(null); };
  const handleLogout = () => { setToken(""); localStorage.removeItem("token"); newChat(); };

  if (!token) return <AuthPage onLogin={(tk) => { setToken(tk); localStorage.setItem("token", tk); }} />;

  const glassFilter = "blur(40px) saturate(180%)";

  return (
    <div style={{ display: "flex", height: "100vh", width: "100vw", overflow: "hidden", background: t.bg, color: t.text, fontFamily: FONT }}>
      <input type="file" ref={fileInputRef} style={{ display: "none" }} onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) handleChatAttachment(f); }} accept=".png,.jpg,.jpeg,.gif,.webp,.txt,.csv" />
      <input type="file" ref={docInputRef} style={{ display: "none" }} onChange={handleFileUpload} accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.txt,.pptx,.ppt" />
      <style>{`
        * { box-sizing: border-box; margin: 0; padding: 0; }
        ::-webkit-scrollbar { width: 4px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: ${dark ? "rgba(255,255,255,0.12)" : "rgba(0,0,0,0.1)"}; border-radius: 10px; }
        textarea { resize: none; outline: none; border: none; }
        button { cursor: pointer; }
        @keyframes dot-bounce { 0%,80%,100% { transform: translateY(0); opacity:.35; } 40% { transform: translateY(-4px); opacity:1; } }
        @keyframes msg-in { from { opacity:0; transform:translateY(5px); } to { opacity:1; transform:translateY(0); } }
        @keyframes spin { to { transform:rotate(360deg); } }
        @keyframes panel-in { from { opacity:0; transform:translateX(20px); } to { opacity:1; transform:translateX(0); } }
      `}</style>

      {/* ── SIDEBAR ── */}
      <div style={{ width: sidebarOpen ? 252 : 0, background: t.surface, backdropFilter: glassFilter, WebkitBackdropFilter: glassFilter, borderRight: `1px solid ${t.border}`, display: "flex", flexDirection: "column", overflow: "hidden", transition: "width 0.22s cubic-bezier(0.4,0,0.2,1)", flexShrink: 0 }}>
        {/* Logo */}
        <div style={{ padding: "16px 14px 12px", borderBottom: `1px solid ${t.borderSubtle}`, flexShrink: 0 }}>
          <div onClick={newChat} style={{ display: "flex", alignItems: "center", gap: 9, cursor: "pointer" }}>
            <div style={{ width: 30, height: 30, background: t.logoBg, borderRadius: 8, display: "flex", alignItems: "center", justifyContent: "center", color: t.logoColor, fontSize: 14, fontWeight: 700, fontFamily: DEVA_FONT, flexShrink: 0 }}>न</div>
            <div style={{ minWidth: 0 }}>
              <div style={{ color: t.text, fontWeight: 700, fontSize: 13.5, fontFamily: FONT, whiteSpace: "nowrap" }}>Nyaya AI</div>
              <div style={{ color: t.text3, fontSize: 9.5, letterSpacing: 0.7, textTransform: "uppercase", fontFamily: FONT, whiteSpace: "nowrap" }}>{ui.logoSubtitle}</div>
            </div>
          </div>
        </div>

        {/* Nav items below logo */}
        <div style={{ padding: "10px 8px 4px", flexShrink: 0 }}>
          <button onClick={newChat} style={{ width: "100%", background: "none", border: "none", color: t.text2, padding: "8px 10px", borderRadius: 8, fontSize: 13, fontWeight: 500, display: "flex", alignItems: "center", gap: 9, fontFamily: FONT, transition: "background 0.12s", cursor: "pointer", textAlign: "left" }}
            onMouseEnter={(e) => { e.currentTarget.style.background = t.surfaceHover; e.currentTarget.style.color = t.text; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = "none"; e.currentTarget.style.color = t.text2; }}
          >
            <span style={{ width: 26, height: 26, borderRadius: 7, background: t.surfaceHover, border: `1px solid ${t.border}`, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}><Icon.Plus /></span>
            {ui.newChat}
          </button>
          <button onClick={() => { setMessages([]); setSessionId(null); setActiveDraft(null); setDraftPanelOpen(false); setChatMode("doc-analyzer"); setView("chat"); setDocContext(null); }} style={{ width: "100%", background: "none", border: "none", color: t.text2, padding: "8px 10px", borderRadius: 8, fontSize: 13, fontWeight: 500, display: "flex", alignItems: "center", gap: 9, fontFamily: FONT, transition: "background 0.12s", cursor: "pointer", textAlign: "left" }}
            onMouseEnter={(e) => { e.currentTarget.style.background = t.accentSoft; e.currentTarget.style.color = t.accent; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = "none"; e.currentTarget.style.color = t.text2; }}
          >
            <span style={{ width: 26, height: 26, borderRadius: 7, background: t.accentSoft, border: `1px solid ${t.accentBorder}`, display: "flex", alignItems: "center", justifyContent: "center", color: t.accent, flexShrink: 0 }}><Icon.FileDoc /></span>
            {ui.documentAnalyzer}
          </button>
        </div>

        {/* Recent chats — scrollable, sits just below nav buttons */}
        {chatHistory.length > 0 && (
          <div style={{ flex: 1, overflowY: "auto", padding: "4px 6px" }}>
            <div style={{ fontSize: 10.5, color: t.text3, fontWeight: 600, letterSpacing: 0.8, textTransform: "uppercase", padding: "6px 8px 4px", fontFamily: FONT }}>{ui.recent}</div>
            {chatHistory.map((c) => (
              <div key={c.id} onClick={() => loadSession(c.id)} style={{ padding: "7px 9px", borderRadius: 7, cursor: "pointer", color: sessionId === c.id ? t.text : t.text2, background: sessionId === c.id ? t.surfaceActive : "transparent", fontSize: 13, marginBottom: 1, display: "flex", alignItems: "center", gap: 8, transition: "background 0.12s", fontFamily: FONT }}
                onMouseEnter={(e) => { if (sessionId !== c.id) e.currentTarget.style.background = t.surfaceHover; }}
                onMouseLeave={(e) => { if (sessionId !== c.id) e.currentTarget.style.background = "transparent"; }}
              >
                <span style={{ opacity: 0.4, flexShrink: 0, display: "flex" }}><Icon.Chat /></span>
                <span style={{ flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{c.title}</span>
              </div>
            ))}
          </div>
        )}
        {chatHistory.length === 0 && <div style={{ flex: 1 }} />}

        {/* Bottom — account */}
        <div style={{ borderTop: `1px solid ${t.borderSubtle}`, flexShrink: 0 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 9, padding: "7px 6px", borderRadius: 8, cursor: "pointer", transition: "background 0.12s" }}
              onMouseEnter={(e) => { e.currentTarget.style.background = t.surfaceHover; }}
              onMouseLeave={(e) => { e.currentTarget.style.background = "transparent"; }}
            >
              <div style={{ width: 28, height: 28, borderRadius: "50%", background: t.surfaceActive, display: "flex", alignItems: "center", justifyContent: "center", color: t.text3 }}>
                <Icon.User />
              </div>
              <div>
                <div style={{ color: t.text, fontSize: 13, fontWeight: 500, fontFamily: FONT }}>{ui.myAccount}</div>
                <div style={{ color: t.red, fontSize: 11, fontWeight: 500, marginTop: 1, cursor: "pointer", fontFamily: FONT }} onClick={handleLogout}>{ui.logOut}</div>
              </div>
          </div>
        </div>
      </div>

      {/* ── MAIN ── */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        {/* Top bar */}
        <div style={{ height: 50, borderBottom: `1px solid ${t.border}`, display: "flex", alignItems: "center", padding: "0 14px", gap: 8, flexShrink: 0, background: t.surface, backdropFilter: glassFilter, WebkitBackdropFilter: glassFilter }}>
          <button onClick={() => setSidebarOpen((v) => !v)} style={{ background: "none", border: "none", color: t.text3, padding: 6, borderRadius: 7, display: "flex", alignItems: "center", cursor: "pointer", transition: "color 0.12s, background 0.12s" }}
            onMouseEnter={(e) => { e.currentTarget.style.color = t.text; e.currentTarget.style.background = t.surfaceHover; }}
            onMouseLeave={(e) => { e.currentTarget.style.color = t.text3; e.currentTarget.style.background = "none"; }}
          ><Icon.SidebarToggle /></button>

          {view === "chat" && chatMode === "doc-analyzer" && (
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ color: t.accent, display: "flex" }}><Icon.FileDoc /></span>
              <span style={{ fontSize: 14, fontWeight: 600, color: t.text, fontFamily: FONT }}>{ui.documentAnalyzer}</span>
            </div>
          )}
          {view === "chat" && chatMode === "chat" && (
            <button onClick={newChat} style={{ background: t.surfaceHover, border: `1px solid ${t.border}`, borderRadius: 7, color: t.text3, fontSize: 12.5, fontWeight: 500, fontFamily: FONT, padding: "4px 10px", display: "flex", alignItems: "center", gap: 4, transition: "all 0.12s" }}
              onMouseEnter={(e) => { e.currentTarget.style.color = t.text; e.currentTarget.style.background = t.surfaceActive; }}
              onMouseLeave={(e) => { e.currentTarget.style.color = t.text3; e.currentTarget.style.background = t.surfaceHover; }}
            ><Icon.Back /> {ui.home}</button>
          )}

          <div style={{ flex: 1 }} />

          {/* Language toggle */}
          <button onClick={toggleLang} title={lang === "en" ? "नेपालीमा हेर्नुहोस्" : "Switch to English"}
            style={{ background: t.surfaceHover, border: `1px solid ${t.border}`, borderRadius: 7, color: t.text2, padding: "4px 10px", fontSize: 12, fontWeight: 600, fontFamily: FONT, cursor: "pointer", transition: "all 0.12s", letterSpacing: 0.3 }}
            onMouseEnter={(e) => { e.currentTarget.style.color = t.text; e.currentTarget.style.background = t.surfaceActive; }}
            onMouseLeave={(e) => { e.currentTarget.style.color = t.text2; e.currentTarget.style.background = t.surfaceHover; }}
          >{lang === "en" ? "नेपाली" : "EN"}</button>

          {/* Dark mode toggle */}
          <button onClick={toggleDark} title={dark ? "Switch to light mode" : "Switch to dark mode"}
            style={{ background: "none", border: "none", color: t.text3, padding: 6, borderRadius: 7, display: "flex", alignItems: "center", cursor: "pointer", transition: "color 0.12s, background 0.12s" }}
            onMouseEnter={(e) => { e.currentTarget.style.color = t.text; e.currentTarget.style.background = t.surfaceHover; }}
            onMouseLeave={(e) => { e.currentTarget.style.color = t.text3; e.currentTarget.style.background = "none"; }}
          >
            {dark ? <Icon.Sun /> : <Icon.Moon />}
          </button>

          {/* Draft toggle */}
          {activeDraft && view === "chat" && (
            <button onClick={() => setDraftPanelOpen((v) => !v)} style={{ display: "flex", alignItems: "center", gap: 6, padding: "5px 11px", borderRadius: 7, background: draftPanelOpen ? t.accent : t.accentSoft, border: `1px solid ${draftPanelOpen ? t.accent : t.accentBorder}`, color: draftPanelOpen ? "#fff" : t.accent, fontSize: 12.5, fontWeight: 500, fontFamily: FONT, cursor: "pointer", transition: "all 0.15s" }}
              onMouseEnter={(e) => { if (!draftPanelOpen) e.currentTarget.style.background = dark ? "rgba(123,121,247,0.2)" : "rgba(88,86,214,0.14)"; }}
              onMouseLeave={(e) => { if (!draftPanelOpen) e.currentTarget.style.background = t.accentSoft; }}
            >
              <Icon.FileText /> {ui.applicationDraft} <Icon.PanelRight />
            </button>
          )}
        </div>

        {/* Content row */}
        <div style={{ flex: 1, display: "flex", overflow: "hidden", minHeight: 0 }}>
          {/* Chat column */}
          <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden", minWidth: 0 }}>
            {view === "home" ? (
              <div style={{ flex: 1, overflow: "auto" }}>
                <HomePage onStart={() => { setView("chat"); setTimeout(() => inputRef.current?.focus(), 80); }} onSuggestion={(s) => { setView("chat"); setTimeout(() => sendMessage(s), 80); }} onFileUpload={triggerFileUpload} t={t} ui={ui} />
              </div>
            ) : (
              <>
                {/* Messages */}
                <div style={{ flex: 1, overflow: "auto", padding: "0 22px" }}>
                  <div style={{ maxWidth: 700, margin: "0 auto" }}>
                    {messages.length === 0 && chatMode === "chat" && (
                      <div style={{ textAlign: "center", padding: "80px 20px 40px" }}>
                        <div style={{ width: 48, height: 48, background: t.surfaceCard, border: `1px solid ${t.border}`, borderRadius: 14, display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 14px", color: t.text, fontSize: 20, fontWeight: 700, fontFamily: DEVA_FONT }}>न</div>
                        <div style={{ fontSize: 20, fontWeight: 600, color: t.text, marginBottom: 7, fontFamily: FONT }}>{ui.chatEmptyTitle}</div>
                        <div style={{ fontSize: 14, color: t.text3, fontFamily: FONT }}>{ui.chatEmptySubtitle}</div>
                      </div>
                    )}
                    {messages.length === 0 && chatMode === "doc-analyzer" && (
                      <DocAnalyzerDropZone
                        onUpload={() => docInputRef.current?.click()}
                        onFileDrop={(f) => handleFile(f)}
                        t={t}
                        ui={ui}
                      />
                    )}
                    {messages.map((msg) => (
                      <ChatMessage key={msg.id} msg={msg} t={t} onOpenDraft={(inc, pl) => { setActiveDraft({ incident: inc, pleading: pl }); setDraftPanelOpen(true); }} />
                    ))}
                    <div ref={bottomRef} style={{ height: 14 }} />
                  </div>
                </div>

                {/* Suggestion chips — only in chat mode */}
                {messages.length === 0 && chatMode === "chat" && (
                  <div style={{ padding: "0 22px 10px" }}>
                    <div style={{ maxWidth: 700, margin: "0 auto", display: "flex", flexWrap: "wrap", gap: 7 }}>
                      {ui.suggestions.map((s, i) => (
                        <button key={i} onClick={() => sendMessage(s)} style={{ background: t.surfaceCard, border: `1px solid ${t.border}`, borderRadius: 20, padding: "6px 13px", fontSize: 12.5, color: t.text3, fontFamily: FONT, transition: "all 0.12s" }}
                          onMouseEnter={(e) => { e.currentTarget.style.color = t.text; e.currentTarget.style.background = t.surfaceMsg; }}
                          onMouseLeave={(e) => { e.currentTarget.style.color = t.text3; e.currentTarget.style.background = t.surfaceCard; }}
                        >{s}</button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Input bar */}
                <div style={{ flexShrink: 0, padding: "12px 22px 24px", background: t.surface, backdropFilter: glassFilter, WebkitBackdropFilter: glassFilter, borderTop: `1px solid ${t.border}` }}>
                  <div style={{ maxWidth: 700, margin: "0 auto" }}>
                    <div style={{ display: "flex", alignItems: "flex-end", gap: 8, background: t.surfaceInput, backdropFilter: "blur(20px)", WebkitBackdropFilter: "blur(20px)", border: `1px solid ${t.border}`, borderRadius: 14, padding: "9px 11px", boxShadow: dark ? "0 4px 20px rgba(0,0,0,0.25)" : "0 4px 20px rgba(0,0,0,0.05)", transition: "border-color 0.15s, box-shadow 0.15s" }}
                      onFocusCapture={(e) => { e.currentTarget.style.borderColor = t.accentBorder; e.currentTarget.style.boxShadow = `0 0 0 3px ${t.accentSoft}`; }}
                      onBlurCapture={(e) => { e.currentTarget.style.borderColor = t.border; e.currentTarget.style.boxShadow = dark ? "0 4px 20px rgba(0,0,0,0.25)" : "0 4px 20px rgba(0,0,0,0.05)"; }}
                    >
                      <button onClick={() => chatMode === "doc-analyzer" ? docInputRef.current?.click() : fileInputRef.current?.click()} disabled={loading} title={chatMode === "doc-analyzer" ? "Upload document" : "Attach image"}
                        style={{ background: chatMode === "doc-analyzer" ? t.accentSoft : "none", border: chatMode === "doc-analyzer" ? `1px solid ${t.accentBorder}` : "none", color: chatMode === "doc-analyzer" ? t.accent : t.text3, padding: "3px 5px", borderRadius: 7, display: "flex", alignItems: "center", flexShrink: 0, cursor: "pointer", transition: "all 0.12s" }}
                        onMouseEnter={(e) => { e.currentTarget.style.opacity = "0.8"; }}
                        onMouseLeave={(e) => { e.currentTarget.style.opacity = "1"; }}
                      >
                        {chatMode === "doc-analyzer" ? <Icon.FileDoc /> : <Icon.Paperclip />}
                      </button>
                      <textarea ref={inputRef} value={input} onChange={(e) => setInput(e.target.value)}
                        onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); } }}
                        placeholder={chatMode === "doc-analyzer" ? ui.docPlaceholder : ui.chatPlaceholder}
                        rows={1}
                        style={{ flex: 1, background: "transparent", fontSize: 15, color: t.text, fontFamily: FONT, lineHeight: 1.55, maxHeight: 140, overflowY: "auto", padding: "2px 0" }}
                        onInput={(e: any) => { e.target.style.height = "auto"; e.target.style.height = e.target.scrollHeight + "px"; }}
                      />
                      <button onClick={() => sendMessage()} disabled={!input.trim() || loading}
                        style={{ width: 34, height: 34, borderRadius: 9, background: !input.trim() || loading ? (dark ? "rgba(255,255,255,0.08)" : "rgba(0,0,0,0.08)") : t.accent, border: "none", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", transition: "background 0.15s", flexShrink: 0 }}
                      >
                        {loading ? <div style={{ width: 13, height: 13, border: `2px solid rgba(255,255,255,0.25)`, borderTopColor: "#fff", borderRadius: "50%", animation: "spin 0.7s linear infinite" }} /> : <Icon.Send />}
                      </button>
                    </div>
                    <div style={{ textAlign: "center", fontSize: 11, color: t.text3, marginTop: 7, fontFamily: FONT }}>
                      {ui.footerDisclaimer}
                    </div>
                  </div>
                </div>
              </>
            )}
          </div>

          {/* Draft panel */}
          {draftPanelOpen && activeDraft && (
            <div style={{ width: 390, flexShrink: 0, borderLeft: `1px solid ${t.border}`, background: t.surface, backdropFilter: glassFilter, WebkitBackdropFilter: glassFilter, display: "flex", flexDirection: "column", overflow: "hidden", animation: "panel-in 0.2s cubic-bezier(0.4,0,0.2,1)" }}>
              <div style={{ padding: "13px 15px", borderBottom: `1px solid ${t.borderSubtle}`, display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
                <span style={{ color: t.accent, display: "flex" }}><Icon.FileText /></span>
                <span style={{ flex: 1, fontSize: 13.5, fontWeight: 600, color: t.text, fontFamily: FONT }}>Legal Application Draft</span>
                <button onClick={() => setDraftPanelOpen(false)} style={{ background: "none", border: "none", color: t.text3, cursor: "pointer", padding: 4, display: "flex", borderRadius: 6, transition: "color 0.12s" }}
                  onMouseEnter={(e) => { e.currentTarget.style.color = t.text; }}
                  onMouseLeave={(e) => { e.currentTarget.style.color = t.text3; }}
                ><Icon.Close /></button>
              </div>

              <div style={{ flex: 1, overflow: "auto", padding: "15px" }}>
                {/* Urgency — minimal in panel too */}
                {activeDraft.incident?.urgency && (() => {
                  const uc = activeDraft.incident.urgency === "CRITICAL" ? t.red : activeDraft.incident.urgency === "URGENT" ? t.warn : t.green;
                  const ul = activeDraft.incident.urgency === "CRITICAL" ? "Critical — act immediately" : activeDraft.incident.urgency === "URGENT" ? "Urgent — file soon" : "Within time limit";
                  return (
                    <div style={{ display: "flex", alignItems: "center", gap: 7, fontSize: 12.5, color: t.text3, fontFamily: FONT, marginBottom: 14 }}>
                      <span style={{ width: 7, height: 7, borderRadius: "50%", background: uc, flexShrink: 0 }} />
                      {ul} · {activeDraft.incident.remaining_hadh_myad_days} days (Hadh-Myad)
                    </div>
                  );
                })()}

                {[
                  { label: "To / Authority", value: activeDraft.pleading.target_authority },
                  { label: "Subject (विषय)", value: activeDraft.pleading.subject_heading },
                ].map(({ label, value }) => (
                  <div key={label} style={{ marginBottom: 13 }}>
                    <div style={{ fontSize: 10, fontWeight: 600, color: t.text3, textTransform: "uppercase", letterSpacing: 0.6, marginBottom: 4, fontFamily: FONT }}>{label}</div>
                    <div style={{ fontSize: 13, fontWeight: 600, color: t.text, fontFamily: `${DEVA_FONT}, ${FONT}`, lineHeight: 1.5 }}>{value}</div>
                  </div>
                ))}

                {[
                  { label: "Statement of Facts (विवरण)", value: activeDraft.pleading.prayer_body },
                  { label: "Relief Sought (माग)", value: activeDraft.pleading.remedy_demanded },
                ].map(({ label, value }) => (
                  <div key={label} style={{ marginBottom: 12 }}>
                    <div style={{ fontSize: 10, fontWeight: 600, color: t.text3, textTransform: "uppercase", letterSpacing: 0.6, marginBottom: 5, fontFamily: FONT }}>{label}</div>
                    <div style={{ fontSize: 13, color: t.text, lineHeight: 1.8, fontFamily: `${DEVA_FONT}, ${FONT}`, whiteSpace: "pre-wrap", background: t.accentSoft, border: `1px solid ${t.accentBorder}`, borderRadius: 9, padding: "10px 12px" }}>{value}</div>
                  </div>
                ))}

                <div style={{ fontSize: 13, color: t.text2, fontFamily: `${DEVA_FONT}, ${FONT}`, background: t.surfaceHover, border: `1px solid ${t.borderSubtle}`, borderRadius: 9, padding: "10px 12px", marginBottom: 14, whiteSpace: "pre-wrap" }}>
                  {activeDraft.pleading.signatory_placeholder}
                </div>

                <button onClick={() => { const text = [`To: ${activeDraft.pleading.target_authority}`, `\n${activeDraft.pleading.subject_heading}`, `\n\n${activeDraft.pleading.prayer_body}`, `\nRelief Sought:\n${activeDraft.pleading.remedy_demanded}`, `\n\n${activeDraft.pleading.signatory_placeholder}`].join("\n"); navigator.clipboard?.writeText(text); }}
                  style={{ width: "100%", padding: "9px 16px", background: t.accent, color: "#fff", border: "none", borderRadius: 9, fontSize: 13, fontWeight: 500, cursor: "pointer", fontFamily: FONT }}
                >
                  Copy Full Application
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
