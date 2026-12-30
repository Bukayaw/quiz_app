import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'api_config.dart';

class RegisterPage extends StatefulWidget {
  const RegisterPage({super.key});

  @override
  State<RegisterPage> createState() => _RegisterPageState();
}

class _RegisterPageState extends State<RegisterPage> {
  final _formKey = GlobalKey<FormState>();

  final nameController = TextEditingController();
  final ageController = TextEditingController();
  final regionController = TextEditingController();
  final addressController = TextEditingController();
  final phoneController = TextEditingController();
  final emailController = TextEditingController();
  final passwordController = TextEditingController();

  bool isLoading = false;
  bool obscurePassword = true;
  String? gender;
  String? registrationMessage;
  bool registrationSucceeded = false;

  String get apiBaseUrl => ApiConfig.baseUrl;

  @override
  void dispose() {
    nameController.dispose();
    ageController.dispose();
    regionController.dispose();
    addressController.dispose();
    phoneController.dispose();
    emailController.dispose();
    passwordController.dispose();
    super.dispose();
  }

  String? validateName(String? value) {
    final name = value?.trim() ?? '';

    if (name.isEmpty) {
      return 'Please enter your full name';
    }

    if (name.length < 6) {
      return 'Full name must be at least 6 characters';
    }

    if (!RegExp(r'^[a-zA-Z ]+$').hasMatch(name)) {
      return 'Use English letters and spaces only';
    }

    return null;
  }

  String? validateAge(String? value) {
    final age = int.tryParse(value?.trim() ?? '');

    if (age == null || age < 1 || age > 120) {
      return 'Enter an age between 1 and 120';
    }

    return null;
  }

  String? validateRegion(String? value) {
    final region = value?.trim() ?? '';

    if (region.isEmpty) {
      return 'Please enter your region';
    }

    if (region.length < 4) {
      return 'Region must be at least 4 characters';
    }

    return null;
  }

  String? validateAddress(String? value) {
    final address = value?.trim() ?? '';

    if (address.isEmpty) {
      return 'Please enter your address';
    }

    if (address.length < 4) {
      return 'Address must be at least 4 characters';
    }

    return null;
  }

  String? validatePhone(String? value) {
    final phone = value?.trim() ?? '';

    if (!RegExp(r'^[79][0-9]{8}$').hasMatch(phone)) {
      return 'Enter 9 digits starting with 9 or 7';
    }

    return null;
  }

  String? validateEmail(String? value) {
    final email = value?.trim() ?? '';

    if (email.isEmpty) {
      return 'Please enter your email';
    }

    if (!RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(email)) {
      return 'Enter a valid email address';
    }

    return null;
  }

  String? validatePassword(String? value) {
    if (value == null || value.length < 8) {
      return 'Password must be at least 8 characters';
    }

    return null;
  }

  void _clearFieldValidationMessage() {
    if (registrationMessage ==
        'Please enter the correct values for the highlighted fields.') {
      setState(() => registrationMessage = null);
    }
  }

  Future<void> registerUser() async {
    setState(() {
      registrationMessage = null;
      registrationSucceeded = false;
    });

    if (!_formKey.currentState!.validate()) {
      setState(() {
        registrationMessage =
            'Please enter the correct values for the highlighted fields.';
      });
      return;
    }

    setState(() => isLoading = true);

    try {
      final response = await http
          .post(
            Uri.parse('$apiBaseUrl/users/register'),
            headers: {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
            body: jsonEncode({
              'full_name': nameController.text.trim(),
              'gender': gender,
              'age': int.parse(ageController.text.trim()),
              'region': regionController.text.trim(),
              'address': addressController.text.trim(),
              'phone': '+251${phoneController.text.trim()}',
              'email': emailController.text.trim(),
              'password': passwordController.text,
            }),
          )
          .timeout(const Duration(seconds: 60));

      final dynamic decoded = response.body.isEmpty
          ? null
          : jsonDecode(response.body);

      if (!mounted) return;

      if (response.statusCode == 201) {
        final Map<String, dynamic> data = decoded is Map<String, dynamic>
            ? decoded
            : {};

        final userId = data['user_id']?.toString() ?? 'Generated';

        // Clear the form after successful registration.
        _formKey.currentState!.reset();
        nameController.clear();
        ageController.clear();
        regionController.clear();
        addressController.clear();
        phoneController.clear();
        emailController.clear();
        passwordController.clear();

        setState(() {
          gender = null;
          obscurePassword = true;
          registrationSucceeded = true;
          registrationMessage =
              'Registration successful. User ID: $userId. You can now log in.';
        });
      } else {
        final dynamic detail = decoded is Map<String, dynamic>
            ? decoded['detail']
            : null;

        String message;

        if (detail is List) {
          message = detail
              .map(
                (item) => item is Map
                    ? (item['msg'] ?? 'Invalid input').toString()
                    : item.toString(),
              )
              .join('\n');
        } else {
          message = detail?.toString() ?? 'Registration failed.';
        }

        setState(() {
          registrationMessage =
              'Registration failed (${response.statusCode}): $message';
        });
      }
    } on TimeoutException {
      if (mounted) {
        setState(() {
          registrationMessage =
              'The server took too long to respond. It may be starting up or '
              'having trouble connecting to its database. Please try again '
              'in a minute.\nRequest URL: $apiBaseUrl/users/register';
        });
      }
    } catch (error) {
      if (mounted) {
        setState(() {
          registrationMessage =
              'Exception (${error.runtimeType}): $error\n'
              'Request URL: $apiBaseUrl/users/register';
        });
      }
    } finally {
      if (mounted) {
        setState(() => isLoading = false);
      }
    }
  }

  InputDecoration fieldDecoration(
    String label, {
    String? hint,
    Widget? prefix,
    Widget? suffix,
  }) {
    const Color borderColor = Color(0xFFB8C5D3);

    return InputDecoration(
      labelText: label,
      hintText: hint,
      prefixIcon: prefix,
      suffixIcon: suffix,
      filled: true,
      fillColor: const Color(0xFFF8FAFC),
      isDense: true,
      constraints: const BoxConstraints(minHeight: 56),
      labelStyle: const TextStyle(color: Color(0xFF52657D), fontSize: 13),
      floatingLabelStyle: const TextStyle(
        color: Color(0xFF087F79),
        fontSize: 13,
      ),
      hintStyle: const TextStyle(
        color: Color(0xFF68788D),
        fontSize: 12,
        fontWeight: FontWeight.w400,
      ),
      prefixIconColor: const Color(0xFF087F79),
      suffixIconColor: const Color(0xFF52657D),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: borderColor, width: 0.8),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: borderColor, width: 0.8),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: Color(0xFF087F79), width: 1.5),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: Color(0xFFFF9B9B)),
      ),
      focusedErrorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: Color(0xFFFF9B9B), width: 1),
      ),
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
    );
  }

  Widget buildTextField({
    required TextEditingController controller,
    required String label,
    required String? Function(String?) validator,
    TextInputType keyboardType = TextInputType.text,
    Widget? prefix,
    Widget? suffix,
    bool obscureText = false,
    int? maxLength,
    String? hint,
    bool enabled = true,
  }) {
    return TextFormField(
      controller: controller,
      enabled: enabled,
      keyboardType: keyboardType,
      obscureText: obscureText,
      maxLength: maxLength,
      validator: validator,
      autovalidateMode: AutovalidateMode.onUserInteraction,
      onChanged: (_) => _clearFieldValidationMessage(),
      style: const TextStyle(color: Color(0xFF17384B)),
      cursorColor: const Color(0xFF35D5C0),
      decoration: fieldDecoration(
        label,
        hint: hint,
        prefix: prefix,
        suffix: suffix,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFE5EBEE),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final bool isWide = constraints.maxWidth >= 800;
            final double minHeight = constraints.maxHeight > 40
                ? constraints.maxHeight - 40
                : 0;

            return Center(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(20),
                child: ConstrainedBox(
                  constraints: BoxConstraints(
                    maxWidth: 1000,
                    minHeight: minHeight,
                  ),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(2),
                    child: isWide
                        ? IntrinsicHeight(
                            child: Row(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                const Expanded(
                                  flex: 5,
                                  child: _RegisterBrandPanel(),
                                ),
                                Expanded(flex: 5, child: _buildFormPanel()),
                              ],
                            ),
                          )
                        : Column(
                            children: [
                              const SizedBox(
                                height: 210,
                                child: _RegisterBrandPanel(compact: true),
                              ),
                              _buildFormPanel(),
                            ],
                          ),
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }

  Widget _buildFormPanel() {
    return Container(
      color: const Color.fromARGB(255, 172, 196, 243),
      padding: const EdgeInsets.symmetric(horizontal: 45, vertical: 45),
      child: Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'REGISTER',
              textAlign: TextAlign.center,
              style: TextStyle(
                color: Colors.white,
                fontSize: 18,
                fontWeight: FontWeight.w500,
                letterSpacing: 2.4,
              ),
            ),
            const SizedBox(height: 6),
            const Text(
              "It's Completly Free",
              textAlign: TextAlign.center,
              style: TextStyle(
                color: Color.fromARGB(255, 4, 106, 62),
                fontSize: 14,
                letterSpacing: 1.4,
              ),
            ),
            const SizedBox(height: 16),
            buildTextField(
              controller: nameController,
              label: 'Full Name',
              hint: 'Please enter your full name',
              validator: validateName,
            ),
            const SizedBox(height: 16),
            DropdownButtonFormField<String>(
              initialValue: gender,
              decoration: fieldDecoration('Gender'),
              autovalidateMode: AutovalidateMode.onUserInteraction,
              items: const [
                DropdownMenuItem(value: 'Male', child: Text('Male')),
                DropdownMenuItem(value: 'Female', child: Text('Female')),
                DropdownMenuItem(value: 'Other', child: Text('Other')),
                DropdownMenuItem(
                  value: 'Prefer not to say',
                  child: Text('Prefer not to say'),
                ),
              ],
              onChanged: (value) {
                setState(() => gender = value);
                _clearFieldValidationMessage();
              },
              validator: (value) =>
                  value == null ? 'Please select your gender' : null,
            ),
            const SizedBox(height: 16),
            buildTextField(
              controller: ageController,
              label: 'Age',
              hint: 'Enter your age',
              keyboardType: TextInputType.number,
              validator: validateAge,
            ),
            const SizedBox(height: 16),
            buildTextField(
              controller: regionController,
              label: 'Region',
              hint: 'Please enter your region',
              validator: validateRegion,
            ),
            const SizedBox(height: 16),
            buildTextField(
              controller: addressController,
              label: 'Address',
              hint: 'Please enter your address',
              validator: validateAddress,
            ),
            const SizedBox(height: 16),
            buildTextField(
              controller: phoneController,
              label: 'Phone Number',
              hint: 'Please enter your phone number',
              keyboardType: TextInputType.phone,
              maxLength: 9,
              validator: validatePhone,
            ),
            const SizedBox(height: 16),
            buildTextField(
              controller: emailController,
              label: 'Email',
              hint: 'Please enter your email',
              keyboardType: TextInputType.emailAddress,
              validator: validateEmail,
            ),
            const SizedBox(height: 16),
            buildTextField(
              controller: passwordController,
              label: 'Password',
              hint: 'Please enter your password',
              obscureText: obscurePassword,
              suffix: IconButton(
                onPressed: () {
                  setState(() {
                    obscurePassword = !obscurePassword;
                  });
                },
                icon: Icon(
                  obscurePassword ? Icons.visibility : Icons.visibility_off,
                ),
              ),
              validator: validatePassword,
            ),
            const SizedBox(height: 16),
            SizedBox(
              height: 40,
              child: ElevatedButton(
                onPressed: isLoading ? null : registerUser,
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF38CFC2),
                  foregroundColor: const Color(0xFF17384B),
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(3),
                  ),
                ),
                child: isLoading
                    ? const SizedBox(
                        width: 24,
                        height: 24,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Color(0xFF17384B),
                        ),
                      )
                    : const Text(
                        'CREATE ACCOUNT',
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                          letterSpacing: 1,
                        ),
                      ),
              ),
            ),
            if (registrationMessage != null) ...[
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: registrationSucceeded
                      ? const Color(0xFF234E54)
                      : const Color(0xFF5A3945),
                  borderRadius: BorderRadius.circular(4),
                  border: Border.all(
                    color: registrationSucceeded
                        ? const Color(0xFF35D5C0)
                        : const Color(0xFFE88B91),
                  ),
                ),
                child: Row(
                  children: [
                    Icon(
                      registrationSucceeded ? Icons.check_circle : Icons.error,
                      color: registrationSucceeded
                          ? const Color(0xFF35D5C0)
                          : const Color(0xFFFFA0A5),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        registrationMessage!,
                        style: const TextStyle(color: Colors.white),
                      ),
                    ),
                  ],
                ),
              ),
            ],
            const SizedBox(height: 8),
            TextButton(
              onPressed: isLoading ? null : () => Navigator.pop(context),
              style: TextButton.styleFrom(
                foregroundColor: const Color.fromARGB(255, 67, 14, 240),
              ),
              child: const Text('Back to Previous Page'),
            ),
          ],
        ),
      ),
    );
  }
}

class _RegisterBrandPanel extends StatelessWidget {
  const _RegisterBrandPanel({this.compact = false});

  final bool compact;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFF3DD6C4), Color(0xFF69D7E5)],
        ),
      ),
      child: Stack(
        clipBehavior: Clip.hardEdge,
        children: [
          Positioned.fill(child: CustomPaint(painter: _BrandWavePainter())),
          Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                SizedBox(
                  width: compact ? 132 : 174,
                  height: compact ? 132 : 174,
                  child: Stack(
                    children: [
                      ClipPath(
                        clipper: _HexagonClipper(),
                        child: const ColoredBox(color: Color(0xFF19C9B2)),
                      ),
                      Positioned.fill(
                        child: Padding(
                          padding: const EdgeInsets.all(6),
                          child: ClipPath(
                            clipper: _HexagonClipper(),
                            child: const ColoredBox(
                              color: Color(0xFF30435C),
                              child: Column(
                                mainAxisAlignment: MainAxisAlignment.center,
                                children: [
                                  Text(
                                    'COMPANY',
                                    style: TextStyle(
                                      color: Color(0xFF35D5C0),
                                      fontSize: 13,
                                      letterSpacing: 2,
                                    ),
                                  ),
                                  Text(
                                    'LOGO',
                                    style: TextStyle(
                                      color: Colors.white,
                                      fontSize: 26,
                                      fontWeight: FontWeight.w800,
                                      letterSpacing: 2,
                                    ),
                                  ),
                                  Text(
                                    'NAME',
                                    style: TextStyle(
                                      color: Color(0xFF35D5C0),
                                      fontSize: 13,
                                      letterSpacing: 2,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                if (!compact) ...[
                  const SizedBox(height: 24),
                  const Text(
                    'CREATE YOUR ACCOUNT',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      color: Color(0xFF174A56),
                      fontSize: 13,
                      fontWeight: FontWeight.w700,
                      letterSpacing: 2,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _BrandWavePainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final whitePaint = Paint()
      ..color = const Color(0xFFFFFFFF).withValues(alpha: 0.42);
    final palePaint = Paint()
      ..color = const Color(0xFFBEEFE7).withValues(alpha: 0.28);

    final topWave = Path()
      ..moveTo(0, size.height * 0.08)
      ..cubicTo(
        size.width * 0.24,
        size.height * 0.02,
        size.width * 0.62,
        size.height * 0.34,
        size.width * 0.96,
        size.height * 0.18,
      )
      ..cubicTo(
        size.width * 0.72,
        size.height * 0.28,
        size.width * 0.48,
        size.height * 0.45,
        size.width * 0.86,
        size.height * 0.52,
      )
      ..cubicTo(
        size.width * 0.46,
        size.height * 0.62,
        size.width * 0.28,
        size.height * 0.32,
        0,
        size.height * 0.48,
      )
      ..close();

    final bottomWave = Path()
      ..moveTo(size.width * 0.05, size.height)
      ..cubicTo(
        size.width * 0.14,
        size.height * 0.70,
        size.width * 0.52,
        size.height * 0.92,
        size.width * 0.46,
        size.height * 0.68,
      )
      ..cubicTo(
        size.width * 0.72,
        size.height * 0.78,
        size.width * 0.66,
        size.height,
        size.width,
        size.height,
      )
      ..close();

    canvas.drawPath(topWave, whitePaint);
    canvas.drawPath(bottomWave, palePaint);

    canvas.drawCircle(
      Offset(size.width * 0.84, size.height * 0.86),
      size.width * 0.15,
      Paint()..color = const Color(0xFFFFFFFF).withValues(alpha: 0.38),
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _HexagonClipper extends CustomClipper<Path> {
  @override
  Path getClip(Size size) {
    return Path()
      ..moveTo(size.width * 0.25, 0)
      ..lineTo(size.width * 0.75, 0)
      ..lineTo(size.width, size.height * 0.5)
      ..lineTo(size.width * 0.75, size.height)
      ..lineTo(size.width * 0.25, size.height)
      ..lineTo(0, size.height * 0.5)
      ..close();
  }

  @override
  bool shouldReclip(covariant CustomClipper<Path> oldClipper) => false;
}
