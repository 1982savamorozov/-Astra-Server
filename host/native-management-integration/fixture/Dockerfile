FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d \
    && chmod 0755 /usr/sbin/policy-rc.d \
    && apt-get update \
    && apt-get install -y --no-install-recommends openssh-server python3 runit passwd util-linux \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /run/sshd /run/astra /etc/astra /opt/astra \
    && chmod 0755 /run/sshd /run/astra /opt/astra
COPY sshd_config /etc/astra/sshd_config
COPY entrypoint.sh /usr/local/bin/astra-management-entrypoint
COPY overflow.py /opt/astra/overflow.py
COPY setup_fixture.py /opt/astra/setup_fixture.py
COPY control_fixture.py /opt/astra/control_fixture.py
RUN chmod 0755 /usr/local/bin/astra-management-entrypoint /opt/astra/overflow.py
EXPOSE 2222
ENTRYPOINT ["/usr/local/bin/astra-management-entrypoint"]
