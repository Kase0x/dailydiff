#docker image build -t dailydiff_docker:1.1 . --network host
# start by pulling the python image
FROM python:3.8-alpine

# copy every content from the local file to the image
COPY ./app/* /app/

#Dependencies for some python modules
RUN apk update && apk add gcc libc-dev libffi-dev

# copy the requirements file into the image
COPY ./requirements.txt /app/requirements.txt

# switch working directory
WORKDIR /app

# install the dependencies and packages in the requirements file
RUN pip install -r requirements.txt

# configure the container to run in an executed manner
ENTRYPOINT [ "python" ]

CMD ["-u","flask-form.py" ]
