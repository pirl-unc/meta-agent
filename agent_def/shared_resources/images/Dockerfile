# The base agent image, as a Docker recipe: the same software layer, the same guard
# and the same managed settings as agent_base.def builds under Apptainer, for a machine
# with no Apptainer. Build it from this folder:
#
#     docker build -t agent_base:$(tr -d '[:space:]' < VERSION) .
#
# Why there are two recipes and not one. Apptainer builds the cluster's images and is
# what every project's lock pins, and a Mac cannot run it: it needs a Linux kernel, and
# Docker Desktop's VM is where a Mac gets one. Both recipes run the same
# `agent_layer.sh`, so the software a session gets is installed by one script; what
# differs is the container format, the test step and how a run binds folders.
#
# Keep the two in step. Every file this copies is a file `agent_base.def` lists in
# %files, every environment line below is one of its %environment lines, and the test
# step runs the same checks its %test section runs. A change to the definition that
# this does not get is a Mac running something the cluster is not, and the Apptainer
# build goes on passing, so nothing reports it:
#
#     python3 tests/test_dockerfile_matches_agent_base.py
#
# reads both recipes and names what this one is missing. Run it after changing either.
# `.dockerignore` names the files this COPYs and excludes the rest of the folder, so
# the build context is a hundred kilobytes rather than every built version under
# versions/; that test checks the two lists agree.
#
# Two things Docker cannot give, both outside this recipe. An Apptainer image's
# filesystem is read-only at run time, and a Docker container's is writable, so under
# Docker the write boundary is what the run binds plus the deny hook in the managed
# settings, and not also the image itself. And the image is built for the machine that
# builds it, arm64 on an Apple Silicon Mac, where the cluster's is x86_64: the software
# layer installs the same pinned versions either way, but no project's lock pins an
# image built here and nothing an agent computes under it is a result the cluster's
# provenance can claim.
#
# A Meta-Agent session on a Mac: tools/run_meta_docker.sh in this repository, which
# builds the docker run command with this repository at /workspace, a Claude home that
# persists between sessions, and the shared skills.
FROM ubuntu:26.04

LABEL name="agent_base"
LABEL base="ubuntu:26.04"

# pins/ holds the exact version of every Python and Node package the layer installs, so
# a rebuild reproduces the software record instead of taking what the index serves that
# day; the layer fails the build when what it installed differs. node_package.json is
# shared by the images; the requirements file is per interpreter.
COPY agent_layer.sh agent_guard.sh agent_deny_hook.sh agent_skill_guard.py \
     agent_software_record.py managed-settings.json managed-claude.md VERSION \
     /opt/agent/
COPY pins/node_package.json /opt/agent/node_package.json
COPY pins/agent_base.requirements.txt /opt/agent/requirements.txt

# The software layer, then the two checks agent_base.def's %post makes after it: that
# the zone TZ names resolves, and the record of what was installed.
RUN set -eu; \
    bash /opt/agent/agent_layer.sh agent_base; \
    [ -f /usr/share/zoneinfo/America/New_York ] \
        || { echo "tzdata is missing: TZ cannot resolve" >&2; exit 1; }; \
    python3 /opt/agent/agent_software_record.py agent_base

# The checks and what they run, copied after the layer above rather than with the rest,
# so that editing one of them re-runs the checks and not the whole install. Docker
# invalidates every layer below a changed COPY, and the install takes minutes.
COPY tests/test_deny_hook.sh tests/test_skill_guard.sh tests/test_guard_workdir.sh \
     tests/test_nested_session.sh tests/test_relative_worktrees.sh \
     tests/image_test.sh /opt/agent/

# Apptainer runs %test as the last step of its build and refuses the image when a check
# fails. Docker has no such step, so the same script runs as a build layer here and this
# build fails the same way.
RUN bash /opt/agent/image_test.sh

# agent_base.def's %environment, line for line. PATH is written out rather than
# prefixed, because a Dockerfile's ENV takes the base image's PATH at build time.
ENV HOME=/claude_home \
    DISABLE_UPDATES=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PATH=/opt/agent/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    NODE_PATH=/opt/agent/node/node_modules \
    PYTHONNOUSERSITE=1 \
    R_LIBS_USER=/nonexistent \
    TZ=America/New_York

# agent_base.def's %runscript. The guard is the only way in, under either format: it
# refuses to start when a writable bind carries no .allow_agent_work, and reports
# everything else it checks as a warning.
ENTRYPOINT ["/usr/local/bin/agent-guard"]
