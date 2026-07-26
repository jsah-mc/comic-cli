{
  rev,
  lib,
  python3,
}:
python3.pkgs.buildPythonApplication {
  pname = "comic-cli";
  version = "${rev}";
  src = ./.;
  pyproject = true;

  build-system = with python3.pkgs; [
    setuptools
  ];

  dependencies = with python3.pkgs; [
    materialyoucolor
    pillow
    requests
  ];

  pythonImportsCheck = ["comic_cli"];

  meta = {
    description = "CLI For The Comic Dotfiles";
    homepage = "https://github.com/jsah-mc/comic-cli";
    license = lib.licenses.gpl3Only;
    mainProgram = "comic";
    platforms = lib.platforms.linux;
  };
}
