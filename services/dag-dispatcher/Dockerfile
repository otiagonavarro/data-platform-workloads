# Serviço no formato AWS Lambda: imagem oficial com o Runtime Interface Emulator embutido.
# Local: POST http://dag-dispatcher:8080/2015-03-31/functions/function/invocations
# AWS:   o mesmo artefato roda como função Lambda (container image), handler dag_dispatcher.handler.handler
FROM public.ecr.aws/lambda/python:3.12

COPY pyproject.toml README.md /tmp/build/
COPY src /tmp/build/src
RUN pip install --no-cache-dir /tmp/build -t ${LAMBDA_TASK_ROOT} && rm -rf /tmp/build

CMD ["dag_dispatcher.handler.handler"]
