import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'api_config.dart';
import 'admin_page.dart';
import 'exam_page.dart';
import 'register_page.dart';

class LoginPage extends StatefulWidget {
  const LoginPage({super.key});

  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final TextEditingController emailController = TextEditingController();

  final TextEditingController passwordController = TextEditingController();

  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();

  bool _obscurePassword = true;
  bool _isLoading = false;
  String? _loginError;

  String get apiBaseUrl => ApiConfig.baseUrl;

  Future<void> login() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }

    setState(() => _loginError = null);

    final String email = emailController.text.trim();
    final String password = passwordController.text;

    if ((email.toLowerCase() == 'bukayaw@gmail.com' ||
            email.toLowerCase() == 'bukayaw@gmail.com') &&
        password == 'B12345') {
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (context) => const AdminPage()),
      );
      return;
    }

    setState(() => _isLoading = true);

    try {
      final response = await http
          .post(
            Uri.parse('${ApiConfig.baseUrl}/users/login'),
            headers: {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
            body: jsonEncode({'email': email, 'password': password}),
          )
          .timeout(const Duration(seconds: 20));

      final decoded = jsonDecode(response.body);

      if (!mounted) return;

      if (response.statusCode == 200 && decoded is Map<String, dynamic>) {
        final role = decoded['role']?.toString().toLowerCase();
        if (role == 'admin') {
          Navigator.pushReplacement(
            context,
            MaterialPageRoute(builder: (context) => const AdminPage()),
          );
        } else if (decoded['user_id'] is num) {
          Navigator.pushReplacement(
            context,
            MaterialPageRoute(
              builder: (context) =>
                  ExamPage(userId: (decoded['user_id'] as num).toInt()),
            ),
          );
        } else {
          setState(
            () => _loginError = 'Login response did not include a user ID.',
          );
        }
      } else {
        final detail = decoded is Map<String, dynamic>
            ? decoded['detail']?.toString()
            : null;
        setState(() {
          _loginError =
              detail ??
              (response.statusCode == 404
                  ? 'This email is not registered. Please sign up first.'
                  : 'Invalid email or password.');
        });
      }
    } catch (_) {
      if (!mounted) return;
      setState(() => _loginError = 'Cannot connect to the login API.');
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  @override
  void dispose() {
    emailController.dispose();
    passwordController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    const Color navy = Color(0xFF073B70);
    const Color blue = Color(0xFF0876C9);
    const Color paleBlue = Color(0xFF5EB5F2);

    return Scaffold(
      backgroundColor: navy,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final bool isWide = constraints.maxWidth >= 860;

            return Stack(
              children: [
                const Positioned.fill(
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      gradient: LinearGradient(
                        begin: Alignment.topLeft,
                        end: Alignment.bottomRight,
                        colors: [blue, navy],
                      ),
                    ),
                  ),
                ),
                Positioned(
                  top: -constraints.maxWidth * 0.18,
                  left: -constraints.maxWidth * 0.12,
                  child: Container(
                    width: constraints.maxWidth * 0.58,
                    height: constraints.maxWidth * 0.58,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: paleBlue.withValues(alpha: 0.12),
                    ),
                  ),
                ),
                Positioned(
                  bottom: -constraints.maxWidth * 0.34,
                  left: constraints.maxWidth * 0.16,
                  child: Container(
                    width: constraints.maxWidth * 0.55,
                    height: constraints.maxWidth * 0.55,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: paleBlue.withValues(alpha: 0.1),
                    ),
                  ),
                ),

                // Positioned(
                //   top: 4,
                //   left: 4,s
                //   child: IconButton(
                //     onPressed: () => Navigator.maybePop(context),
                //     icon: const Icon(Icons.arrow_back, color: Colors.white),
                //     tooltip: 'Back',
                //   ),
                // ),
                Center(
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.fromLTRB(24, 56, 24, 24),
                    child: ConstrainedBox(
                      constraints: BoxConstraints(
                        maxWidth: 1120,
                        minHeight: isWide ? 520 : 0,
                      ),
                      child: isWide
                          ? Row(
                              children: [
                                const Expanded(
                                  flex: 6,
                                  child: Padding(
                                    padding: EdgeInsets.fromLTRB(5, 5, 20, 90),
                                    child: _WelcomeContent(),
                                  ),
                                ),
                                Expanded(
                                  flex: 5,
                                  child: _buildSignInCard(blue),
                                ),
                              ],
                            )
                          : Column(
                              children: [
                                const Padding(
                                  padding: EdgeInsets.fromLTRB(8, 8, 8, 28),
                                  child: _WelcomeContent(compact: true),
                                ),
                                _buildSignInCard(blue),
                              ],
                            ),
                    ),
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }

  Widget _buildSignInCard(Color blue) {
    final OutlineInputBorder fieldBorder = OutlineInputBorder(
      borderRadius: BorderRadius.circular(10),
      borderSide: const BorderSide(color: Color(0xFFD8E1EA)),
    );

    return Container(
      margin: const EdgeInsets.all(24),
      padding: const EdgeInsets.all(45),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(22),
        boxShadow: const [
          BoxShadow(
            color: Color(0x3300213F),
            blurRadius: 28,
            offset: Offset(0, 14),
          ),
        ],
      ),
      child: Form(
        key: _formKey,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Sign in',
              style: TextStyle(
                color: Color(0xFF123B61),
                fontSize: 30,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 6),
            const Text(
              'Enter your email and password to continue.',
              style: TextStyle(color: Color(0xFF718096), fontSize: 13),
            ),
            const SizedBox(height: 26),
            TextFormField(
              controller: emailController,
              keyboardType: TextInputType.emailAddress,
              autovalidateMode: AutovalidateMode.onUserInteraction,
              onChanged: (_) {
                if (_loginError != null) {
                  setState(() => _loginError = null);
                }
              },
              decoration: InputDecoration(
                labelText: 'Email',
                hintText: 'Enter your email',
                prefixIcon: const Icon(Icons.email_outlined),
                filled: true,
                fillColor: const Color(0xFFFBFCFE),
                border: fieldBorder,
                enabledBorder: fieldBorder,
                focusedBorder: fieldBorder.copyWith(
                  borderSide: BorderSide(color: blue, width: 1.5),
                ),
              ),
              validator: (value) {
                if (value == null || value.trim().isEmpty) {
                  return 'Please enter your email';
                }

                if (!RegExp(
                  r'^[^@\s]+@[^@\s]+\.[^@\s]+$',
                ).hasMatch(value.trim())) {
                  return 'Enter a valid email address';
                }

                return null;
              },
            ),
            const SizedBox(height: 16),
            TextFormField(
              controller: passwordController,
              obscureText: _obscurePassword,
              autovalidateMode: AutovalidateMode.onUserInteraction,
              onChanged: (_) {
                if (_loginError != null) {
                  setState(() => _loginError = null);
                }
              },
              decoration: InputDecoration(
                labelText: 'Password',
                hintText: 'Enter your password',
                prefixIcon: const Icon(Icons.lock_outline),
                suffixIcon: IconButton(
                  onPressed: () {
                    setState(() {
                      _obscurePassword = !_obscurePassword;
                    });
                  },
                  icon: Icon(
                    _obscurePassword ? Icons.visibility : Icons.visibility_off,
                  ),
                ),
                filled: true,
                fillColor: const Color(0xFFFBFCFE),
                border: fieldBorder,
                enabledBorder: fieldBorder,
                focusedBorder: fieldBorder.copyWith(
                  borderSide: BorderSide(color: blue, width: 1.5),
                ),
              ),
              validator: (value) {
                if (value == null || value.isEmpty) {
                  return 'Please enter your password';
                }
                return null;
              },
            ),
            if (_loginError != null) ...[
              const SizedBox(height: 12),
              Text(
                _loginError!,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  color: Color(0xFFB42318),
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
            const SizedBox(height: 22),
            SizedBox(
              height: 48,
              child: ElevatedButton(
                onPressed: _isLoading ? null : login,
                style: ElevatedButton.styleFrom(
                  backgroundColor: blue,
                  foregroundColor: Colors.white,
                  elevation: 3,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(10),
                  ),
                ),
                child: _isLoading
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : const Text(
                        'Sign in',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
              ),
            ),
            const SizedBox(height: 20),
            Wrap(
              alignment: WrapAlignment.center,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                const Text(
                  "Don't have an account?",
                  style: TextStyle(color: Color(0xFF718096), fontSize: 13),
                ),
                TextButton(
                  onPressed: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) => const RegisterPage(),
                      ),
                    );
                  },
                  child: const Text(
                    'Sign up',
                    style: TextStyle(
                      color: Color(0xFF0876C9),
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _WelcomeContent extends StatelessWidget {
  const _WelcomeContent({this.compact = false});

  final bool compact;

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: compact
          ? CrossAxisAlignment.center
          : CrossAxisAlignment.start,
      children: [
        Text(
          'WELL COME TO LOGIN PAGE',
          textAlign: compact ? TextAlign.center : TextAlign.start,
          style: const TextStyle(
            color: Colors.white,
            fontSize: 30,
            fontWeight: FontWeight.w800,
            letterSpacing: 2,
          ),
        ),
        const SizedBox(height: 12),
        Text(
          'If you have an account please enter your email and password to sign in. if you don\'t have an account, please sign up to create one.',
          textAlign: compact ? TextAlign.center : TextAlign.start,
          style: const TextStyle(
            color: Color(0xFFD9EEFF),
            fontSize: 13,
            fontWeight: FontWeight.w700,
            letterSpacing: 1.3,
          ),
        ),
        const SizedBox(height: 18),
        ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 360),
          child: Text(
            'Completing the registration process is mandatory to access all available features and services',
            textAlign: compact ? TextAlign.center : TextAlign.start,
            style: const TextStyle(
              color: Color(0xFFD7E9F8),
              fontSize: 14,
              height: 1.7,
            ),
          ),
        ),
      ],
    );
  }
}
