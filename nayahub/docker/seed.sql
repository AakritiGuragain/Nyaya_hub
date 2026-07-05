INSERT INTO nkp_precedents (nkp_index, judicial_doctrine, actionable_recommendation, statute_source)
VALUES
(
    'NKP 2080 - Decision No. 10245',
    'Contracts entered into under undue influence or material misrepresentation are voidable at the option of the aggrieved party.',
    'File a rescission petition in the District Court within the statutory limitation period.',
    'Muluki Civil Code, 2074'
),
(
    'NKP 2079 - Decision No. 9812',
    'Termination of employment without adhering to due process and dynamic notice windows constitutes a compensable breach.',
    'Formulate a dispute claim targeting back-wages and structural severance remedies.',
    'Labor Act, 2074'
)
ON CONFLICT (nkp_index) DO NOTHING;
