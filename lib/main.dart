import 'package:flutter/material.dart';
//import 'home_page.dart';
import 'login_page.dart';

void main() {
  runApp(const QuizApp());
}

class QuizApp extends StatelessWidget {
  const QuizApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Quiz App',
      theme: ThemeData(useMaterial3: true),
      home: const LoginPage(),
    );
  }
}
