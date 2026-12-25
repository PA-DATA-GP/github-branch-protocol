#!/usr/bin/env bash
# Runs a bash script from this workspace on a Google Cloud server, through Google's tunnel.
#
#   on_server.sh add-key PROJECT ZONE USER SERVER          adds an SSH key to PROJECT for 8 hours, after the user's yes
#   on_server.sh run PROJECT ZONE USER SERVER LOGIN FILE   connects as USER and runs FILE as LOGIN, from LOGIN's home folder
set -euo pipefail

case "${1:-} $#" in
  "add-key 5" | "run 7") mode=$1 project=$2 zone=$3 user=$4 server=$5 ;;
  *) sed -n 's/^#   //p' "$0" >&2; exit 2 ;;
esac
where=(--project "$project" --zone "$zone")
id_file=~/.ssh/$project.$server.server-id

# Some sessions set CLOUDSDK_AUTH_ACCESS_TOKEN to a stand-in, and gcloud would use it in place of the sign-in.
unset CLOUDSDK_AUTH_ACCESS_TOKEN LC_ALL
export CLOUDSDK_CORE_VERBOSITY=error CLOUDSDK_CORE_DISABLE_USAGE_REPORTING=1

if [ "$mode" = add-key ]; then
  command -v ssh >/dev/null || { apt-get update -qq && apt-get install -y -qq openssh-client; } >/dev/null 2>&1
  gcloud compute ssh "$user@$server" "${where[@]}" --tunnel-through-iap --ssh-key-expire-after=8h --quiet --command true
  gcloud compute instances describe "$server" "${where[@]}" --format='value(id)' >"$id_file"
  echo "The SSH key works on $server until $(date -u -d '+8 hours' '+%Y-%m-%d %H:%M') UTC."
  exit
fi

login=$6 file=$7
bash -n "$file"
# A key older than 7.5 hours is about to expire.
if [ -z "$(find "$id_file" -mmin -450 2>/dev/null)" ]; then
  echo "STOP: this workspace has no SSH key for $server. Run add-key after the user's yes." >&2
  exit 3
fi
exec ssh -T -i ~/.ssh/google_compute_engine -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=30 \
  -o StrictHostKeyChecking=yes -o UserKnownHostsFile=~/.ssh/google_compute_known_hosts \
  -o HostKeyAlias="compute.$(cat "$id_file")" \
  -o ProxyCommand="gcloud compute start-iap-tunnel $server %p --listen-on-stdin ${where[*]}" \
  "$user@$server" "sudo -n -H -u $login bash -c 'cd && exec bash -s'" <"$file"
