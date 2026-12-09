# Users Applications


## Moving the Application to Another Django Project

The `users` application can be transferred to another Django project along with its templates, without having to rebuild its presentation structure.

**Important:** This application uses a **custom user model**. Therefore, the new project must be configured accordingly.

You will also need to configure its dependencies in the new project, particularly:

- `INSTALLED_APPS`: Register the `users` application.
- `AUTH_USER_MODEL`: Point to the custom user model defined in the `users` application.
- `URLs`: Include the application's URL configuration in the project's main URL configuration.

**Important consideration:** Custom User Models have a particular requirement. Django needs to know about the custom user model from the very first migrations of each project. It is not as straightforward as copying a regular application into an existing project that already has a different user model and applied migrations.

For this reason, it is best to design `users` as a reusable application from the beginning.