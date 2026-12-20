import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Choice, Question


class QuestionModelTests(TestCase):
    def test_was_published_recently_with_future_question(self):
        time = timezone.now() + datetime.timedelta(days=30)
        future_question = Question(pub_date=time)
        self.assertIs(future_question.was_published_recently(), False)

    def test_was_published_recently_with_old_question(self):
        time = timezone.now() - datetime.timedelta(days=1, seconds=1)
        old_question = Question(pub_date=time)
        self.assertIs(old_question.was_published_recently(), False)

    def test_was_published_recently_with_recent_question(self):
        time = timezone.now() - datetime.timedelta(
            hours=23, minutes=59, seconds=59
        )
        recent_question = Question(pub_date=time)
        self.assertIs(recent_question.was_published_recently(), True)


def create_question(question_text, days):
    time = timezone.now() + datetime.timedelta(days=days)
    return Question.objects.create(question_text=question_text, pub_date=time)


class QuestionIndexViewTests(TestCase):
    def test_no_questions(self):
        response = self.client.get(reverse('polls:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No polls are available.')
        self.assertQuerySetEqual(response.context['latest_question_list'], [])

    def test_past_question(self):
        question = create_question(question_text='Past question.', days=-30)
        response = self.client.get(reverse('polls:index'))
        self.assertQuerySetEqual(
            response.context['latest_question_list'],
            [question],
        )

    def test_future_question(self):
        create_question(question_text='Future question.', days=30)
        response = self.client.get(reverse('polls:index'))
        self.assertContains(response, 'No polls are available.')
        self.assertQuerySetEqual(response.context['latest_question_list'], [])

    def test_future_question_and_past_question(self):
        question = create_question(question_text='Past question.', days=-30)
        create_question(question_text='Future question.', days=30)
        response = self.client.get(reverse('polls:index'))
        self.assertQuerySetEqual(
            response.context['latest_question_list'],
            [question],
        )

    def test_two_past_questions(self):
        question1 = create_question(question_text='Past question 1.', days=-30)
        question2 = create_question(question_text='Past question 2.', days=-5)
        response = self.client.get(reverse('polls:index'))
        self.assertQuerySetEqual(
            response.context['latest_question_list'],
            [question2, question1],
        )


class QuestionDetailViewTests(TestCase):
    def test_future_question(self):
        future_question = create_question(
            question_text='Future question.', days=5
        )
        url = reverse('polls:detail', args=(future_question.id,))
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_past_question(self):
        past_question = create_question(
            question_text='Past Question.', days=-5
        )
        url = reverse('polls:detail', args=(past_question.id,))
        response = self.client.get(url)
        self.assertContains(response, past_question.question_text)


class LoginViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='alice',
            password='correct-password',
        )

    def test_login_page_is_available(self):
        response = self.client.get(reverse('login'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'registration/login.html')

    def test_valid_credentials_log_user_in_and_redirect_to_polls(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'alice', 'password': 'correct-password'},
        )

        self.assertRedirects(response, reverse('polls:index'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_invalid_credentials_do_not_log_user_in(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'alice', 'password': 'wrong-password'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, "didn't match")


class RegistrationViewTests(TestCase):
    def test_signup_page_is_available(self):
        response = self.client.get(reverse('signup'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'registration/signup.html')

    def test_valid_signup_creates_user_with_hashed_password(self):
        password = 'correct-horse-battery!47'
        response = self.client.post(
            reverse('signup'),
            {
                'username': 'newuser',
                'password1': password,
                'password2': password,
            },
        )

        self.assertRedirects(response, reverse('login'))
        user = get_user_model().objects.get(username='newuser')
        self.assertTrue(user.check_password(password))
        self.assertNotEqual(user.password, password)

    def test_mismatched_passwords_do_not_create_user(self):
        response = self.client.post(
            reverse('signup'),
            {
                'username': 'newuser',
                'password1': 'correct-horse-battery!47',
                'password2': 'different-password-47!',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            get_user_model().objects.filter(username='newuser').exists()
        )

#test for polls that are not published yet
#class UnpublishedQuestionAccessTests(TestCase):
    #def test_future_question_results_return_404(self):
        #future_question = create_question(
            #question_text='Future question.', days=5
        #)
        #url = reverse('polls:results', args=(future_question.id,))
        #response = self.client.get(url)
        #self.assertEqual(response.status_code, 404)

    #def test_future_question_cannot_be_voted_on(self):
        #future_question = create_question(
            #question_text='Future question.', days=5
        #)
        #choice = Choice.objects.create(
            #question=future_question,
            #choice_text='A choice',
        #)
        #url = reverse('polls:vote', args=(future_question.id,))
        #response = self.client.post(url, {'choice': choice.id})
        #self.assertEqual(response.status_code, 404)
        #choice.refresh_from_db()
        #self.assertEqual(choice.votes, 0)
