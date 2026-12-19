# Exercises the workflow's test step: terraform_data needs no provider, so this runs offline.
run "environment_reaches_the_marker" {
  command = plan
  variables {
    environment = "staging"
  }

  assert {
    condition     = terraform_data.release.input.environment == "staging"
    error_message = "the environment variable must reach the release marker"
  }
}
