# Microsoft runtime distribution decision — draft for owner review

## Evidence
- RC6 Windows startup owner-confirmed; supplied archive SHA-256 8778326f7122b990fdcd5946231c1c3298c8463fc110348403a75571f01c6491; 44 payload hashes independently matched; source commit 69032fd84ede8f6466bb06fad26f0bc4763f2b24.
- Actual RC6 Python-LICENSE.txt contains the Additional Conditions for this Windows binary build, also published at https://github.com/python/cpython/blob/v3.14.10/PC/crtlicense.txt. It addresses downstream distribution and separates Microsoft components from Python and programs running on Python.
- Owner supplied official Visual Studio Community 2026 terms, 1 October 2025 (VS2026_Comm_ENU.1033), sections 2(b), 8(a)-(c). Section 8 permits listed redistributable code and authorised downstream distribution, subject to significant functionality, end-user/distributor protection terms, indemnity and other restrictions.
- Owner supplied official Visual C++ V14 Redistributable and Runtime terms, 1 October 2025 (Cpp_v14_ENU.1033). Section 4 limits redistribution under that standalone end-user licence. It is not itself a developer redistribution grant.
- Microsoft's 2026 Distributable List: https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution. Microsoft compiler version guidance identifies 14.51 as a supported 2026 toolset family; this does not establish the precise origin or licence status of every bundled file.

## Candidate implementation
RC7 copies the Microsoft runtime EULA text (from the supplied document; pagination removed) into the package and embedded application resources. On first launch of the frozen Windows build users may accept or decline those terms. Acceptance stores only a notice hash locally; source launch is unaffected. This is not an assertion that the runtime EULA by itself covers every applicable downstream condition. The source and GPL grant remain separate and unrestricted by the Microsoft prompt.

## Outstanding redistribution questions and validation
- Confirm that the downstream rights described by CPython cover this exact PyInstaller bundle, including unmodified DLLs and embedded Microsoft code, and determine whether any Community licence indemnity or other distributor obligation attaches to CmdSand. Do not accept terms on behalf of the owner. If necessary seek clarification from Microsoft/PSF or qualified legal advice.
- Confirm the proposed end-user acceptance text and distribution mechanism satisfy the applicable downstream terms without placing further restrictions on GPL-covered application code. If not, revise distribution design; source-only remains a separate option.
- Test native Windows acceptance, decline, repeat launch, changed terms and clean-machine compatibility; verify the actual RC7 archive, manifest and source tag. Test normal security enabled.
- Resolve remaining game reference policy uncertainty and other release gates. Owner does not wish to contact Egosoft at this stage; retain independent branding, visible disclaimer and local-only reference description. This is not a formal rights grant.

RC7 owner-reported Windows acceptance/decline/restart and history restoration passed; archive verification passed. The owner requested publication after the residual questions were explained. This records the owner's release preference, not a legal opinion, acceptance of any indemnity or other obligations, or a claim that rights are conclusively established. See COMMUNITY_PREVIEW.md.
