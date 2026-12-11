pipeline {
    agent any

    environment {
        IMAGE = "registry.example.com/datamind/bi-api"
        TAG = "${env.BUILD_NUMBER}"
    }

    stages {
        stage('Checkout') {
            steps { checkout scm }
        }

        stage('Install') {
            steps { sh 'pip install -e ".[dev]"' }
        }

        stage('Unit Test') {
            steps { sh 'pytest -q' }
        }

        stage('Evaluation Gate') {
            steps {
                sh 'python scripts/run_eval.py --output eval/reports/jenkins.json'
                sh 'python -c "import json; r=json.load(open(\'eval/reports/jenkins.json\')); assert r[\'gate\'][\'passed\'], r[\'gate\']"'
            }
        }

        stage('Build Image') {
            steps {
                sh 'docker build -t $IMAGE:$TAG .'
                sh 'docker push $IMAGE:$TAG'
            }
        }

        stage('Deploy Canary') {
            steps {
                sh 'helm upgrade --install datamind-bi deploy/helm --namespace datamind --set global.imageTag=$TAG --set api.replicaCount=1'
            }
        }
    }

    post {
        failure {
            echo 'Pipeline failed: block release and rollback canary.'
        }
    }
}
