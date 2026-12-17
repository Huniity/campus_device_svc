

sub:
	az account show

tfvars:
	cp terraform.tfvars.example terraforms.tfvars

plan:
	terraform plan -var-file=terraforms.tfvars

apply:
	terraform apply -var-file=terraforms.tfvars

destroy:
	terraform destroy -var-file=terraforms.tfvars

test:
	uv run pytest -v

requirements:
	uv pip compile pyproject.toml \
  	--python-version 3.15 \
  	-o requirements.txt


deploy-tests: test
	func azure functionapp publish campus-tests-device-func-ad27 --python
	