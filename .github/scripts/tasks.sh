#!/bin/bash

# Initiate the value for all the needed options
SECRET_PASSPHRASE=empty

##########################################
# Define the functions that will be used #
##########################################

# function to get the additional options to any command
function getOptionsFunc() {
  echo "Extracting the options from the following arguments:"
  echo "=> $@"

  echo "Currently the changed options are as following:"
  while [ true ]; do
    if [ "${1,,}" == "--secret" -o "${1,,}" == "-s" ]; then
      SECRET_PASSPHRASE=$2
      shift 2
      echo "=> SECRET_PASSPHRASE"
    else
      break
    fi
  done
}

function helpFunc() {
  # Display Help
  echo "Common tasks you can do with tasks"
  echo "Syntax: yarn task [operation] [options]"
  echo
  echo "operation:"
  echo "get_envs      --secret/-s <value>                 => Get/Decryption the encrapted .env files from Github"
  echo "share_envs    --secret/-s <value>                 => Share/Encryption the .env files so you can push it to Github"
  echo "options:"
  echo "--secret / -s         <value>         # [Required] The secret passphrase you need to encrypt/decrypt the files"
  echo
}

#################################################################
##### Take the command as the 1st argumment or display help #####
#################################################################
if [ "${1,,}" == "--help" -o "${1,,}" == "-h" ]; then
  helpFunc

## Encrypting/Decrypting the project .env files  ##
###################################################
elif [ "${1,,}" == "get_envs" ]; then
  echo "Selected option: [get_envs]"

  shift 1
  getOptionsFunc "$@" # Extracting the options

  if [ "${SECRET_PASSPHRASE,,}" == "empty" ]; then
    echo "The gpg decryption secret passphrase was not provided"
    echo "Please provide the gpg secret passphrase:"
    read SECRET_PASSPHRASE
  fi

  echo "Decrypting the app .env files started"
  gpg --quiet --batch --yes --passphrase="$SECRET_PASSPHRASE" --output ./.env.dev --decrypt ./.github/scripts/secrets/.env.dev.gpg

elif [ "${1,,}" == "share_envs" ]; then
  # This is a gpg encryption script that we can use in local machine to encrypt the updated env files to share it
  echo "Selected option: [share_envs] Encrypting the app .env files (saving them as secrets)"

  shift 1
  getOptionsFunc "$@" # Extracting the options

  if [ "${SECRET_PASSPHRASE,,}" == "empty" ]; then
    echo "The gpg encryption secret passphrase was not provided"
    echo "Please provide the gpg secret passphrase:"
    read SECRET_PASSPHRASE
  fi

  gpg --quiet --batch --yes --passphrase="$SECRET_PASSPHRASE" --output ./.github/scripts/secrets/.env.dev.gpg --symmetric ./.env.dev

  echo "Ecrypting the app .env files finished , you should see the encrypted files in the ./secrets folder"

else
  printf "\n    !!! No operation was selected !!!   \n\n"
  helpFunc

fi
