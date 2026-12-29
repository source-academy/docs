# The backend API

The [backend](./architecture/backend) offers the HTTP API that the frontend uses: signing in, courses, assessments, submissions, grading and the rest. All its paths begin with `/v2`.

## Reference

**[The API reference](https://docs.sourceacademy.org/backend/)** lists every route with its parameters, request body and responses.

- It is generated from the annotations in the backend's controllers, and published from the `main` branch on every change. A deployed backend may be older or newer.
- It is for reading only: you cannot send requests from it.
- Most requests need an access token, sent as `Authorization: Bearer <token>`. [Working on the backend](https://github.com/source-academy/backend/blob/main/docs/development.md) says how to get one for a local backend.

## On your own machine

Set up the backend as its [README](https://github.com/source-academy/backend#developer-setup) says, and start it with `mix phx.server`. The description of the code that you are running is then at `http://localhost:4000/swagger`.

## Changing the API

The description is kept with the code that it describes. A route that you add needs a `swagger_path` annotation in its controller: a test of the backend fails for a route without one.
