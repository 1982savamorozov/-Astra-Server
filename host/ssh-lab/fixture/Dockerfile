FROM ubuntu:24.04
RUN printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d \
    && chmod 0755 /usr/sbin/policy-rc.d \
    && apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends openssh-server python3 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --shell /bin/sh astra \
    && passwd -d astra \
    && mkdir -p /run/sshd /run/astra /opt/astra \
    && chmod 0755 /run/astra
COPY --chmod=0644 status_snapshot.py /opt/astra/status_snapshot.py
COPY sshd_config /etc/astra-sshd.conf
COPY command.sh /usr/local/bin/astra-fixture
COPY entrypoint.sh /usr/local/bin/astra-fixture-entrypoint
RUN chmod 0755 /usr/local/bin/astra-fixture /usr/local/bin/astra-fixture-entrypoint
ENTRYPOINT ["/usr/local/bin/astra-fixture-entrypoint"]
