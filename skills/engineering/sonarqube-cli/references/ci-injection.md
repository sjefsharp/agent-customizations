# CI injection

Store the token as a CI secret and inject it under the CLI name. Never put it in a command line or commit it.

## GitHub Actions

```yaml
- name: Install SonarQube CLI
  run: curl -o- https://raw.githubusercontent.com/SonarSource/sonarqube-cli/refs/heads/master/user-scripts/install.sh | bash
- name: Scan for secrets
  env:
    SONARQUBE_CLI_TOKEN: ${{ secrets.SONARQUBE_TOKEN }}
    SONARQUBE_CLI_ORG: my-org
  run: |
    export PATH="$HOME/.local/share/sonarqube-cli/bin:$PATH"
    sonar analyze secrets .
```

## GitLab CI

```yaml
sonar-secrets:
  image: ubuntu:latest
  variables:
    SONARQUBE_CLI_TOKEN: $SONARQUBE_TOKEN
    SONARQUBE_CLI_ORG: my-org
  before_script:
    - apt-get update && apt-get install -y curl
    - curl -o- https://raw.githubusercontent.com/SonarSource/sonarqube-cli/refs/heads/master/user-scripts/install.sh | bash
    - export PATH="$HOME/.local/share/sonarqube-cli/bin:$PATH"
  script:
    - sonar analyze secrets .
```

`sonar analyze secrets` exits `51` when a secret is found, failing the job by default.

## PowerShell session scope

Use `setx` or System Properties to persist these (session scope via `$env:`):

```powershell
$env:SONARQUBE_CLI_TOKEN="***"
$env:SONARQUBE_CLI_ORG = "<YourOrganizationKey>"
$env:SONARQUBE_CLI_SERVER = "https://sonarqube.us"
sonar list issues -p <YourProjectKey>
```
