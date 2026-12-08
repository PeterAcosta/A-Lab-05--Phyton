# Users Applications




## Moving the Application to Another Django Project

The `users` application can be transferred to another Django project along with its templates, without having to rebuild its presentation structure.

**Important:** This application uses a **custom user model**. Therefore, the new project must be configured accordingly.

You will also need to configure its dependencies in the new project, particularly:

- `INSTALLED_APPS`: Register the `users` application.
- `AUTH_USER_MODEL`: Point to the custom user model defined in the `users` application.
- `URLs`: Include the application's URL configuration in the project's main URL configuration.

This ensures that the application works correctly in its new project environment.