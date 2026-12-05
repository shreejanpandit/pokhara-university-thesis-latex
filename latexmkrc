$pdf_mode = 5; # XeLaTeX (required for Times New Roman)
if (-x "$ENV{HOME}/.local/bin/biber-arm64") {
    $biber = "$ENV{HOME}/.local/bin/biber-arm64 %O %S";
}
