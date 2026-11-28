#!/bin/bash
set -e

IMAGE="${DEPLOY_IMAGE:?set DEPLOY_IMAGE to the ECR repository name}"

# A release names a commit, so a checkout with changes that no commit holds
# builds without one.
if [ -z "$(git status --porcelain)" ]; then
  RELEASE="$(git rev-parse HEAD)"
else
  RELEASE=""
  echo "uncommitted changes: building without a release" >&2
fi

# Where the pages send their errors. A browser DSN is public: every page load
# hands it out.
BROWSER_DSN="https://e39ddd139be11ca51cd9b6a66dcf43ad@o509944.ingest.us.sentry.io/4512510065442816"

docker build --ssh default \
  --build-arg SCALE_ENVIRONMENT=prod \
  --build-arg SCALE_RELEASE="$RELEASE" \
  --build-arg SCALE_SENTRY_BROWSER_DSN="$BROWSER_DSN" \
  -t "$IMAGE" .

REGION="${DEPLOY_AWS_REGION:?set DEPLOY_AWS_REGION to the region of the ECR registry}"
ACCOUNT_ID="${DEPLOY_AWS_ACCOUNT_ID:?set DEPLOY_AWS_ACCOUNT_ID to the AWS account that owns the registry}"
PROFILE="${DEPLOY_AWS_PROFILE:?set DEPLOY_AWS_PROFILE to the AWS CLI profile that can push to the registry}"
ECR_ENDPOINT="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"

aws --profile "$PROFILE" ecr get-login-password --region "$REGION" \
| docker login --username AWS --password-stdin "$ECR_ENDPOINT"

docker tag "$IMAGE" "$ECR_ENDPOINT/$IMAGE"
docker push "$ECR_ENDPOINT/$IMAGE"
