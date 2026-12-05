% =============================================================================
% pu-fost-thesis.cls
% Pokhara University — Faculty of Science and Technology (FoST)
% MSc Thesis Document Class ("A Guideline for the Preparation of Master's Thesis", 2019)
% =============================================================================
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{pu-fost-thesis}[2026/12/05 Pokhara University FoST MSc Thesis Class]

\LoadClass[12pt,a4paper,openany]{report}

% ---------- Margins (PU Guideline Sec. 2 / p. 19: 3 cm left, 2.5 cm top/bottom/right) ----------
\RequirePackage[a4paper,left=3cm,right=2.5cm,top=2.5cm,bottom=2.5cm,headheight=14pt]{geometry}

% ---------- Fonts: Times New Roman everywhere (XeLaTeX required for exact font) ----------
\RequirePackage{iftex}
\ifXeTeX
  \RequirePackage{amsmath}
  \RequirePackage{fontspec}
  \setmainfont{Times New Roman}
  \setsansfont{Times New Roman}
  \setmonofont{Times New Roman}
  \RequirePackage{unicode-math}
  \setmathfont{texgyretermes-math.otf}
  \setmathfont[range={up/{num,latin,Latin,greek,Greek}}]{Times New Roman}
  \setmathfont[range={it/{latin,Latin,greek,Greek}}]{Times New Roman Italic}
  \setmathfont[range={bfup/{num,latin,Latin}}]{Times New Roman Bold}
  \setmathfont[range={"0028-"0029,"002B,"002C,"002E,"002F,"003A,"003B,"003C,"003D,"003E,"005B,"005D,"00B1,"00D7,"2026,"2212}]{Times New Roman}
\else
  \RequirePackage{newtxtext,newtxmath}
\fi

% ---------- Body text, spacing, and no hyphenation (PU Guideline p. 19) ----------
\RequirePackage{setspace}
\setstretch{1.5}
\setlength{\parskip}{6pt plus 1pt minus 1pt}
\setlength{\parindent}{0pt}
\RequirePackage[none]{hyphenat}
\sloppy\emergencystretch=3em

% Body text 12 bp (Word points); Word's 1.5 lines = 20.7 pt (single = 13.8 bp)
\renewcommand\normalsize{%
  \@setfontsize\normalsize{12bp}{13.8bp}%
  \abovedisplayskip 12\p@ \@plus3\p@ \@minus7\p@
  \abovedisplayshortskip \z@ \@plus3\p@
  \belowdisplayshortskip 6.5\p@ \@plus3.5\p@ \@minus3\p@
  \belowdisplayskip \abovedisplayskip
  \let\@listi\@listI}
\normalsize
\newlength{\PuFourSpaces}\setlength{\PuFourSpaces}{4\fontdimen2\font}

% ---------- Core packages ----------
\RequirePackage{microtype,graphicx,booktabs,array,longtable,tabularx,xltabular,ragged2e,enumitem,float,needspace,rotating,changepage}
\RequirePackage[section]{placeins}
\RequirePackage{tikz}
\usetikzlibrary{arrows.meta,positioning,shapes.geometric,calc}

\setlist[itemize]{itemsep=2pt, parsep=0pt, topsep=4pt, partopsep=0pt}
\setlist[enumerate]{itemsep=2pt, parsep=0pt, topsep=4pt, partopsep=0pt}

\AtBeginEnvironment{table}{\setstretch{1.15}}
\renewcommand{\arraystretch}{1.15}
\renewcommand{\topfraction}{0.85}
\renewcommand{\bottomfraction}{0.7}
\renewcommand{\textfraction}{0.15}
\renewcommand{\floatpagefraction}{0.75}
\setcounter{topnumber}{3}
\setcounter{bottomnumber}{2}
\setcounter{totalnumber}{4}

% ---------- Captions & References to Figures/Equations (Appendices 16-17, p. 19) ----------
\RequirePackage{caption}
\captionsetup{font=normalsize,labelfont=normalfont,textfont=normalfont,justification=raggedright,singlelinecheck=false}
\DeclareCaptionLabelSeparator{pudot}{.\space}
\captionsetup[table]{labelsep=pudot,justification=raggedright,singlelinecheck=false,position=top}
\DeclareCaptionFont{puEleven}{\fontsize{11bp}{12.65bp}\selectfont}
\captionsetup[figure]{font=puEleven,labelsep=space,justification=raggedright,singlelinecheck=false,position=bottom}
\renewcommand{\figurename}{Fig.}
\newcommand{\eqnref}[1]{Eq.~(\ref{#1})}

% ---------- Page numbers: 12 pt centered in footer ----------
\RequirePackage{fancyhdr}
\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{0pt}
\fancyfoot[C]{\fontsize{12bp}{13.8bp}\selectfont\thepage}
\fancypagestyle{plain}{\fancyhf{}\renewcommand{\headrulewidth}{0pt}%
  \fancyfoot[C]{\fontsize{12bp}{13.8bp}\selectfont\thepage}}
\fancypagestyle{coverpage}{\fancyhf{}\renewcommand{\headrulewidth}{0pt}}

% ---------- Hyperref & URLs (Times New Roman for links too) ----------
\RequirePackage[hidelinks]{hyperref}
\renewcommand{\ttdefault}{\rmdefault}
\urlstyle{same}
\RequirePackage{csquotes}

% ---------- Harvard Referencing (PU Guideline pp. 15-17) ----------
\RequirePackage[backend=biber,style=authoryear,sorting=nyt,maxcitenames=2,mincitenames=1,maxbibnames=3,minbibnames=1,giveninits=true,uniquename=false,uniquelist=false,dashed=false,date=year,urldate=long]{biblatex}
\DeclareNameAlias{sortname}{family-given}
\DeclareNameAlias{default}{family-given}
\renewcommand*{\nameyeardelim}{\addcomma\space}
\DeclareDelimFormat[bib]{nameyeardelim}{\addcomma\space}
\renewbibmacro*{date+extradate}{\printtext{\printlabeldateextra}}
\DeclareFieldFormat*{title}{#1}
\DeclareFieldFormat[book]{title}{\mkbibemph{#1}}
\DeclareFieldFormat[article]{number}{\mkbibparens{#1}}
\renewbibmacro*{volume+number+eid}{\setunit{\addcomma\space}\printfield{volume}\setunit*{\addspace}\printfield{number}}
\renewbibmacro*{in:}{\ifentrytype{article}{}{\printtext{\bibstring{in}\intitlepunct}}}
\DeclareFieldFormat{pages}{pp.#1}
\DeclareDelimFormat[parencite,parencites,cite]{finalnamedelim}{\addspace\&\space}
\DeclareDelimFormat[textcite,textcites]{finalnamedelim}{\addspace\bibstring{and}\space}
\DeclareDelimFormat[parencite,parencites,cite,textcite,textcites]{andothersdelim}{\addcomma\space}
\DeclareDelimFormat[bib]{finalnamedelim}{\addcomma\space\bibstring{and}\space}
\DeclareFieldFormat{url}{Available at:\space\url{#1}}
\DeclareFieldFormat{doi}{DOI:\space\mbox{#1}}
\DeclareFieldFormat{eprint:arxiv}{arXiv:\space\mbox{#1}}
\AtBeginDocument{\biburlnumskip=0mu\biburlucskip=0mu\biburllcskip=0mu}
\appto\biburlsetup{\Urlmuskip=0mu\relax}

% ---------- Chapter & Section Headings (p. 9): 12 bp bold, left-aligned, ALL CAPS chapters ----------
\RequirePackage[compact]{titlesec}
\titleformat{\section}{\bfseries\normalsize}{\thesection}{0.8em}{}
\titleformat{\subsection}{\bfseries\normalsize}{\thesubsection}{0.8em}{}
\titleformat{\subsubsection}{\bfseries\normalsize}{\thesubsubsection}{0.8em}{}
\titlespacing*{\section}{0pt}{-4.5pt}{-5pt}
\titlespacing*{\subsection}{0pt}{-4.5pt}{-5pt}
\titlespacing*{\subsubsection}{0pt}{-4.5pt}{-5pt}

\newcommand{\Pu@chapterhead}[1]{%
  {\raggedright\bfseries\normalsize \MakeUppercase{\@chapapp}~\thechapter\par}%
  \vspace{-\parskip}%
  {\raggedright\bfseries\normalsize \MakeUppercase{#1}\par}\vspace{-\parskip}}
\newcommand{\Pu@bodystarhead}[1]{{\raggedright\bfseries\normalsize \MakeUppercase{#1}\par}}

% ---------- Table of Contents & Lists (Appendices 10-15) ----------
\RequirePackage{tocloft}
\newif\ifPuInAppendix
\newcommand{\PuTocChapter}[2]{\par\vspace{13.8pt}%
  {\noindent\bfseries CHAPTER~#1\par}{\noindent\normalfont #2\par}}

\makeatletter
\newcommand{\Pu@chapter}[1]{%
  \cleardoublepage\setlength{\parindent}{0pt}%
  \refstepcounter{chapter}%
  \typeout{\@chapapp\space\thechapter.}%
  \ifPuInAppendix\else
    \addtocontents{toc}{\protect\PuTocChapter{\thechapter}{\MakeUppercase{#1}}}%
  \fi
  \pdfbookmark[0]{\@chapapp\space\thechapter\space\MakeUppercase{#1}}{chapter.\thechapter}%
  \chaptermark{#1}%
  \Pu@chapterhead{#1}%
  \@afterheading}
\newcommand{\Pu@schapter}[1]{%
  \cleardoublepage\setlength{\parindent}{0pt}\chaptermark{#1}\Pu@bodystarhead{#1}\@afterheading}
\renewcommand{\chapter}{\@ifstar{\Pu@schapter}{\Pu@chapter}}

\defbibheading{bibintoc}[REFERENCES]{%
  \chapter*{#1}\phantomsection
  \addtocontents{toc}{\protect\vspace{13.8pt}}\addcontentsline{toc}{prelim}{#1}}

\let\Pu@appendix\appendix
\renewcommand{\appendix}{%
  \Pu@appendix\clearpage\PuInAppendixtrue
  \phantomsection\addcontentsline{toc}{prelim}{APPENDICES}%
  \addtocontents{toc}{\protect\setcounter{tocdepth}{-1}}}

% ---------- Preliminary Pages (Appendices 5-9) ----------
\newlength{\PuFmTop}\setlength{\PuFmTop}{40.5pt}
\newlength{\PuFmAfter}\setlength{\PuFmAfter}{31pt}
\ExplSyntaxOn
\cs_new_protected:Npn \pu_titlecase:Nn #1#2
  { \tl_set:Ne #1 { \text_titlecase_first:n { \text_lowercase:n {#2} } } }
\NewDocumentCommand{\PuTitlecase}{mm}{ \pu_titlecase:Nn #1 {#2} }
\ExplSyntaxOff
\newcommand{\fmpage}[1]{%
  \clearpage\thispagestyle{fancy}%
  \PuTitlecase\Pu@fmtitle{#1}%
  \vspace*{\PuFmTop}%
  {\centering\bfseries\fontsize{16bp}{16bp}\selectfont
   \ifstrequal{#1}{ABSTRACT}{ABSTRACT}{\Pu@fmtitle}\par}%
  \phantomsection\addcontentsline{toc}{prelim}{\Pu@fmtitle}%
  \vspace{\PuFmAfter}%
  \setlength{\parindent}{\PuFourSpaces}}

% Signature block: 3 blank lines (14 bp at 1.5 spacing + 10 pt after = 34.15 bp each)
\newlength{\PuBlankFourteen}\setlength{\PuBlankFourteen}{34.15bp}
\newlength{\PuSigGap}\setlength{\PuSigGap}{3\PuBlankFourteen}
\newcommand{\PuSignature}[1]{%
  \par\vspace{\PuSigGap}{\let\\\par\setlength{\parskip}{1.1pt}\setlength{\parindent}{0pt}#1\par}}

% ---------- Lists (Appendices 10-15) ----------
\newlength{\PuAbbrGap}\setlength{\PuAbbrGap}{88.7pt}
\newcommand{\PuListHeading}[1]{{\centering\bfseries\fontsize{14bp}{14bp}\selectfont #1\par}}
\newcommand{\PuTitlePageRow}[3]{%
  \vspace{#2}\noindent\hspace*{#1}\textbf{Title}\hfill\textbf{Page}\par\vspace{#3}}
\newcommand{\Pu@startlist}[3]{%
  \cleardoublepage\begingroup\setlength{\parskip}{0pt}\setlength{\parindent}{0pt}\let\addvspace\@gobble
  \PuListHeading{#1}%
  \phantomsection\addcontentsline{toc}{prelim}{#2}%
  \PuListBody{#3}\endgroup}
\newcommand{\PuListBody}[1]{%
  \ifstrequal{#1}{toc}
    {{\setstretch{1}\begin{adjustwidth}{0.52cm}{1.6cm}\PuTitlePageRow{2.36cm}{69pt}{14pt}\@starttoc{toc}\end{adjustwidth}}}
    {{\setstretch{1.5}\begin{adjustwidth}{0cm}{1.9cm}\PuTitlePageRow{2.37cm}{62.5pt}{7.2pt}\@starttoc{#1}\end{adjustwidth}}}}

\renewcommand{\contentsname}{Table of Content}
\renewcommand{\listtablename}{List of tables}
\renewcommand{\listfigurename}{List of figures}
\AfterEndPreamble{%
  \renewcommand{\tableofcontents}{\Pu@startlist{\contentsname}{Table of contents}{toc}}%
  \renewcommand{\listoftables}{\Pu@startlist{\listtablename}{List of tables}{lot}}%
  \renewcommand{\listoffigures}{\Pu@startlist{\listfigurename}{List of figures}{lof}}}

\newcommand{\l@prelim}[2]{\par\noindent{\normalfont #1}\hfill{\normalfont #2}\par}
\def\toclevel@prelim{0}

\newcommand{\fmlistpage}[1]{%
  \clearpage\thispagestyle{fancy}\setlength{\parindent}{0pt}%
  \ifstrequal{#1}{LIST OF APPENDICES}
    {\PuListHeading{List of appendices}\phantomsection\addcontentsline{toc}{prelim}{List of appendices}}
    {\PuListHeading{List of abbreviations/acronyms}\phantomsection\addcontentsline{toc}{prelim}{Abbreviations/Acronyms}%
     \vspace{\PuAbbrGap}}}

\setlength{\cftbeforechapskip}{13.8pt}
\renewcommand{\cftchapfont}{\normalfont}\renewcommand{\cftchappagefont}{\normalfont}
\renewcommand{\cftchappresnum}{}\renewcommand{\cftchapaftersnum}{}\renewcommand{\cftchapaftersnumb}{}
\setlength{\cftchapindent}{0pt}\setlength{\cftchapnumwidth}{0pt}
\renewcommand{\cftchapleader}{\hfill}
\setlength{\cftsecindent}{0.36cm}\setlength{\cftsecnumwidth}{1.1cm}
\setlength{\cftsubsecindent}{1.14cm}\setlength{\cftsubsecnumwidth}{1.4cm}
\renewcommand{\cftsecaftersnum}{.}\renewcommand{\cftsubsecaftersnum}{.}
\renewcommand{\cftsecleader}{\hfill}\renewcommand{\cftsubsecleader}{\hfill}
\renewcommand{\cftsecpagefont}{\normalfont}\renewcommand{\cftsubsecpagefont}{\normalfont}

\renewcommand{\cfttabpresnum}{Table~}\renewcommand{\cftfigpresnum}{Fig.~}
\setlength{\cfttabindent}{0pt}\setlength{\cftfigindent}{0pt}
\setlength{\cfttabnumwidth}{2.55cm}\setlength{\cftfignumwidth}{2.55cm}
\renewcommand{\cfttableader}{\hfill}\renewcommand{\cftfigleader}{\hfill}
\setlength{\cftbeforetabskip}{0pt}\setlength{\cftbeforefigskip}{0pt}
\cftsetrmarg{2.55em plus 1fil}

\newcommand{\Pu@listentry}[3]{%
  \par\begingroup\rightskip=2.55em plus 1fil\parfillskip=0pt plus 1fil
  \def\numberline##1{\hb@xt@2.55cm{#1##1\hfil}}%
  \noindent\rlap{\hb@xt@\linewidth{\hfill\normalfont #3}}#2%
  \parshape 2 \@totalleftmargin \linewidth \dimexpr\@totalleftmargin+2.55cm\relax \dimexpr\linewidth-2.55cm\relax
  \par\endgroup}
\renewcommand*{\l@table}[2]{\Pu@listentry{Table~}{#1}{#2}}
\renewcommand*{\l@figure}[2]{\Pu@listentry{Fig.~}{#1}{#2}}
\makeatother

% ---------- Metadata Macros (override in metadata.tex) ----------
\newcommand{\ThesisTitle}{[Title of Your Master's Thesis]}
\newcommand{\ProposalTitle}{\ThesisTitle}
\newcommand{\AuthorName}{[Student Full Name]}
\newcommand{\AuthorRegNo}{[2024-1-23-XXXX]}
\newcommand{\AuthorRollNo}{[Exam Roll Number]}
\newcommand{\AuthorEmail}{[student@example.com]}
\newcommand{\DegreeName}{Master of Science in Computer Science}
\newcommand{\DegreeAbbrev}{Master of Science (M.Sc.) in Computer Science}
\newcommand{\UniversityName}{Pokhara University}
\newcommand{\FacultyName}{Faculty of Science and Technology}
\newcommand{\SchoolName}{School of Engineering}
\newcommand{\SubmissionCity}{Pokhara, Nepal}
\newcommand{\SubmissionMonth}{December}
\newcommand{\SubmissionYear}{2026}
\newcommand{\SupervisorName}{[Supervisor Name]}
\newcommand{\SupervisorDesignation}{[Designation]}
\newcommand{\ExternalExaminerName}{[Name of External Examiner]}
\newcommand{\DepartmentHeadName}{[Name of Head of Department / Director]}
\newcommand{\ThesisKeywords}{keyword one, keyword two, keyword three, keyword four}

% ---------- Cover and Title Page (Appendices 1 & 3) ----------
\newcommand{\PuAt}[3]{%
  \begin{tikzpicture}[remember picture,overlay]
    \node[anchor=base,inner sep=0pt,text width=15.5cm,align=center,
          font=\fontsize{#2bp}{\dimexpr #2bp*1150/1000\relax}\selectfont]
      at ([xshift=10.75cm,yshift=-#1cm-2.5cm]current page.north west) {#3};
  \end{tikzpicture}}
\newcommand{\PuLogoAt}[1]{%
  \begin{tikzpicture}[remember picture,overlay]
    \node[anchor=north,inner sep=0pt] at ([xshift=10.75cm,yshift=-#1cm-2.5cm]current page.north west)
      {\IfFileExists{figures/pu_logo.png}{\includegraphics[width=1.6in,height=1.6in]{figures/pu_logo}}{}};
  \end{tikzpicture}}

\newcommand{\GuidelineCover}{%
  \begin{titlepage}\null
  \PuAt{0.48}{16}{Thesis for the Degree of \DegreeName}%
  \PuAt{1.67}{20}{\bfseries \ThesisTitle}%
  \PuLogoAt{6.54}%
  \PuAt{15.31}{16}{\bfseries \AuthorName}%
  \PuAt{16.09}{16}{\bfseries (PU Registration Number: \AuthorRegNo)}%
  \PuAt{17.84}{16}{\bfseries \SchoolName}%
  \PuAt{18.65}{16}{\bfseries \FacultyName}%
  \PuAt{19.38}{16}{\bfseries \UniversityName, Nepal}%
  \PuAt{21.86}{16}{\bfseries \SubmissionMonth, \SubmissionYear}%
  \end{titlepage}}

\newcommand{\GuidelineTitlePage}{%
  \clearpage\thispagestyle{empty}\null
  \PuAt{0.48}{16}{Thesis for the Degree of \DegreeName}%
  \PuAt{2.80}{20}{\bfseries \ThesisTitle}%
  \PuAt{8.79}{16}{\bfseries Supervised by \SupervisorName}%
  \PuAt{10.10}{16}{A thesis submitted in partial fulfilment of the requirements for the degree of \DegreeName}%
  \PuAt{16.02}{16}{\bfseries \AuthorName}%
  \PuAt{16.79}{16}{\bfseries (PU Registration Number: \AuthorRegNo)}%
  \PuAt{19.75}{16}{\bfseries \SchoolName}%
  \PuAt{20.56}{16}{\bfseries \FacultyName}%
  \PuAt{21.29}{16}{\bfseries \UniversityName, Nepal}%
  \PuAt{22.62}{16}{\bfseries \SubmissionMonth, \SubmissionYear}%
  \clearpage}

\endinput
